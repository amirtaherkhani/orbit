package orbit

import (
	"context"
	"errors"
	"fmt"
	"slices"
	"strings"
	"sync"
	"testing"
	"time"

	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/mock"
	"github.com/stretchr/testify/require"

	"github.com/grafana/grafana/pkg/apimachinery/identity"
	"github.com/grafana/grafana/pkg/infra/db"
	"github.com/grafana/grafana/pkg/orbit/migrations"
	"github.com/grafana/grafana/pkg/registry"
	"github.com/grafana/grafana/pkg/services/accesscontrol"
	"github.com/grafana/grafana/pkg/services/accesscontrol/acimpl"
	"github.com/grafana/grafana/pkg/services/dashboards"
	"github.com/grafana/grafana/pkg/services/featuremgmt"
	"github.com/grafana/grafana/pkg/services/org"
	"github.com/grafana/grafana/pkg/services/org/orgimpl"
	"github.com/grafana/grafana/pkg/services/org/orgtest"
	"github.com/grafana/grafana/pkg/services/sqlstore"
	"github.com/grafana/grafana/pkg/services/user"
	"github.com/grafana/grafana/pkg/setting"
	"github.com/grafana/grafana/pkg/storage/legacysql"
	"github.com/grafana/grafana/pkg/util/testutil"
)

// memStore is one table: row ID to organisation.
type memStore struct {
	rows    map[int64]int64
	deletes [][]int64
}

func (m *memStore) orgIDsInUse(context.Context, string) ([]int64, error) {
	ids := make([]int64, 0, len(m.rows))
	for _, orgID := range m.rows {
		ids = append(ids, orgID)
	}
	slices.Sort(ids)
	return slices.Compact(ids), nil
}

func (m *memStore) rowIDsOfOrg(_ context.Context, _ string, orgID int64, limit int) ([]int64, error) {
	var ids []int64
	for id, o := range m.rows {
		if o == orgID {
			ids = append(ids, id)
		}
	}
	slices.Sort(ids)
	return ids[:min(limit, len(ids))], nil
}

func (m *memStore) deleteRows(_ context.Context, _ string, ids []int64) (int64, error) {
	m.deletes = append(m.deletes, ids)
	for _, id := range ids {
		delete(m.rows, id)
	}
	return int64(len(ids)), nil
}

// fakeOrgs is Grafana's organisation service. The list and the single lookup can
// disagree, as they can while an organisation is created.
type fakeOrgs struct {
	*orgtest.FakeOrgService
	listed   []int64
	listErr  error
	found    []int64
	getErr   map[int64]error
	onLookup func(orgID int64)
}

func (f *fakeOrgs) Search(context.Context, *org.SearchOrgsQuery) ([]*org.OrgDTO, error) {
	orgs := make([]*org.OrgDTO, 0, len(f.listed))
	for _, id := range f.listed {
		orgs = append(orgs, &org.OrgDTO{ID: id})
	}
	return orgs, f.listErr
}

func (f *fakeOrgs) GetByID(_ context.Context, q *org.GetOrgByIDQuery) (*org.Org, error) {
	if f.onLookup != nil {
		f.onLookup(q.ID)
	}
	if err := f.getErr[q.ID]; err != nil {
		return nil, err
	}
	if slices.Contains(f.found, q.ID) {
		return &org.Org{ID: q.ID}, nil
	}
	return nil, org.ErrOrgNotFound.Errorf("failed to get org by ID: %d", q.ID)
}

type fakeLock struct {
	acquired    bool
	calls       int
	maxInterval time.Duration
}

func (f *fakeLock) LockAndExecute(ctx context.Context, _ string, maxInterval time.Duration, fn func(context.Context)) error {
	f.calls++
	f.maxInterval = maxInterval
	if f.acquired {
		fn(ctx)
	}
	return nil
}

func newTestCleaner(s orphanStore, orgs org.Service, lock serverLock) *orphanCleaner {
	return newOrphanCleaner(setting.NewCfg(), s, &grafanaOrgs{service: orgs}, lock)
}

func TestCleanRemovesOnlyRowsOfDeletedOrgs(t *testing.T) {
	boom := errors.New("db down")
	tests := []struct {
		name    string
		rows    map[int64]int64
		orgs    *fakeOrgs
		want    map[int64]int64
		wantErr error
	}{
		{
			name: "rows of a deleted organisation go, rows of a live one stay",
			rows: map[int64]int64{1: 1, 2: 7, 3: 7},
			orgs: &fakeOrgs{listed: []int64{1, 2}},
			want: map[int64]int64{1: 1},
		},
		{
			name: "an organisation that is only missing from the list keeps its rows",
			rows: map[int64]int64{1: 1, 2: 7},
			orgs: &fakeOrgs{listed: []int64{1}, found: []int64{7}},
			want: map[int64]int64{1: 1, 2: 7},
		},
		{
			name:    "an error of the lookup keeps the rows, and the other organisations are still cleaned",
			rows:    map[int64]int64{1: 1, 2: 7, 3: 8},
			orgs:    &fakeOrgs{listed: []int64{1}, getErr: map[int64]error{7: boom}},
			want:    map[int64]int64{1: 1, 2: 7},
			wantErr: boom,
		},
		{
			name:    "an error of the list keeps everything",
			rows:    map[int64]int64{1: 1, 2: 7},
			orgs:    &fakeOrgs{listErr: boom},
			want:    map[int64]int64{1: 1, 2: 7},
			wantErr: boom,
		},
		{
			name:    "an empty list keeps everything",
			rows:    map[int64]int64{1: 1, 2: 7},
			orgs:    &fakeOrgs{},
			want:    map[int64]int64{1: 1, 2: 7},
			wantErr: errNoOrgs,
		},
		{
			name: "rows without an organisation stay",
			rows: map[int64]int64{1: 0, 2: -1, 3: 7},
			orgs: &fakeOrgs{listed: []int64{1}},
			want: map[int64]int64{1: 0, 2: -1},
		},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			s := &memStore{rows: tt.rows}
			err := newTestCleaner(s, tt.orgs, nil).clean(t.Context())
			if tt.wantErr == nil {
				require.NoError(t, err)
			} else {
				require.ErrorIs(t, err, tt.wantErr)
			}
			assert.Equal(t, tt.want, s.rows)
		})
	}
}

func TestCleanWorksInBatches(t *testing.T) {
	s := &memStore{rows: map[int64]int64{}}
	for id := int64(1); id <= 2*cleanupBatchSize+50; id++ {
		s.rows[id] = 7
	}
	require.NoError(t, newTestCleaner(s, &fakeOrgs{listed: []int64{1}}, nil).clean(t.Context()))

	assert.Empty(t, s.rows)
	require.Len(t, s.deletes, 3)
	assert.Len(t, s.deletes[0], cleanupBatchSize)
	assert.Len(t, s.deletes[1], cleanupBatchSize)
	assert.Len(t, s.deletes[2], 50)
}

// An organisation created again with the same ID while the job runs: the row it
// writes after the job has read the old ones must stay.
func TestCleanKeepsRowsWrittenDuringTheRun(t *testing.T) {
	s := &memStore{rows: map[int64]int64{1: 7}}
	orgs := &fakeOrgs{listed: []int64{1}}
	orgs.onLookup = func(int64) {
		if len(s.deletes) == 0 { // The first lookup still says "gone".
			s.rows[2] = 7
			return
		}
		orgs.found = []int64{7}
	}
	require.NoError(t, newTestCleaner(s, orgs, nil).clean(t.Context()))
	assert.Equal(t, map[int64]int64{2: 7}, s.rows)
}

func TestTickRunsOnlyWithTheLock(t *testing.T) {
	s := &memStore{rows: map[int64]int64{1: 7}}
	lock := &fakeLock{}
	c := newTestCleaner(s, &fakeOrgs{listed: []int64{1}}, lock)

	c.tick(t.Context())
	assert.Len(t, s.rows, 1, "another replica holds the lock")
	assert.Equal(t, cleanupInterval, lock.maxInterval)

	lock.acquired = true
	c.tick(t.Context())
	assert.Empty(t, s.rows)
}

func TestRunCleansAtStartAndStopsWithGrafana(t *testing.T) {
	s := &memStore{rows: map[int64]int64{1: 7}}
	c := newTestCleaner(s, &fakeOrgs{listed: []int64{1}}, &fakeLock{acquired: true})
	ctx, cancel := context.WithCancel(t.Context())
	cancel()
	require.ErrorIs(t, c.run(ctx), context.Canceled)
	assert.Empty(t, s.rows)
}

func TestCleanupCanBeSwitchedOff(t *testing.T) {
	isDisabled := func(cfg *setting.Cfg) bool {
		return registry.IsDisabled(&Service{cleaner: newOrphanCleaner(cfg, nil, nil, nil)})
	}
	assert.False(t, isDisabled(setting.NewCfg()), "on by default")

	cfg := setting.NewCfg()
	cfg.Raw.Section("orbit").Key("orphan_cleanup_enabled").SetValue("false")
	assert.True(t, isDisabled(cfg))

	t.Setenv("GF_ORBIT_ORPHAN_CLEANUP_ENABLED", "false")
	assert.True(t, isDisabled(setting.NewCfg()))
}

// deleteOrg deletes an organisation the way Grafana's API does. The stack ID
// skips only the call to Grafana's API server, which these tests do not run.
func deleteOrg(t *testing.T, sqlStore *sqlstore.SQLStore, orgID int64) {
	t.Helper()
	cfg := setting.NewCfg()
	cfg.StackID = "1"
	dashboardService := dashboards.NewFakeDashboardService(t)
	dashboardService.On("DeleteAllDashboards", mock.Anything, orgID).Return(nil)
	deletion, err := orgimpl.ProvideDeletionService(legacysql.NewDatabaseProvider(sqlStore), cfg, dashboardService,
		acimpl.ProvideAccessControl(featuremgmt.WithFeatures()), nil)
	require.NoError(t, err)
	ctx := identity.WithRequester(t.Context(), &user.SignedInUser{
		OrgID:       1,
		Permissions: map[int64]map[string][]string{1: {accesscontrol.ActionOrgsDelete: {}}},
	})
	require.NoError(t, deletion.Delete(ctx, &org.DeleteOrgCommand{ID: orgID}))
}

func insertLifecycles(t *testing.T, sqlStore *sqlstore.SQLStore, orgID int64, pluginIDs ...string) {
	t.Helper()
	now := time.Now().UTC().Truncate(time.Second)
	unknownUser := int64(999)
	rows := make([]*AppLifecycle, 0, len(pluginIDs))
	for _, id := range pluginIDs {
		rows = append(rows, &AppLifecycle{OrgID: orgID, PluginID: id, Status: "enabled", AcceptedBy: &unknownUser, Created: now, Updated: now})
	}
	require.NoError(t, sqlStore.WithDbSession(t.Context(), func(sess *db.Session) error {
		_, err := sess.InsertMulti(rows)
		return err
	}))
}

// TestIntegrationOrphanCleanup runs the job with Grafana's own organisation
// service, organisation delete and server lock, on the database GRAFANA_TEST_DB
// selects.
func TestIntegrationOrphanCleanup(t *testing.T) {
	testutil.SkipIntegrationTestInShortMode(t)

	cfg := setting.NewCfg()
	sqlStore := db.NewTestStore(t, db.WithCfg(cfg))
	first, orgService := provideOrbit(t, sqlStore, cfg)
	second, _ := provideOrbit(t, sqlStore, cfg)

	newOrg := func(name string) int64 {
		o, err := orgService.CreateWithMember(t.Context(), &org.CreateOrgCommand{Name: name, UserID: 1})
		require.NoError(t, err)
		return o.ID
	}
	countRows := func(orgID int64) int {
		rows, err := (&sqlStoreImpl{db: sqlStore}).listAppLifecycles(t.Context(), orgID)
		require.NoError(t, err)
		return len(rows)
	}

	live, deleted := newOrg("live"), newOrg("deleted")
	many := make([]string, 0, 2*cleanupBatchSize+50)
	for i := range cap(many) {
		many = append(many, fmt.Sprintf("app-%d", i))
	}
	insertLifecycles(t, sqlStore, deleted, many...)
	// No plugin is loaded here and user 999 does not exist: neither removes a row.
	insertLifecycles(t, sqlStore, live, "uninstalled-app", "acme-app")
	insertLifecycles(t, sqlStore, 0, "no-org-app")

	require.NoError(t, first.cleaner.clean(t.Context()))
	require.Equal(t, len(many), countRows(deleted), "the organisation still exists")

	deleteOrg(t, sqlStore, deleted)
	require.Equal(t, len(many), countRows(deleted), "Grafana does not know Orbit's rows")

	// Two servers start at the same time: Grafana's lock lets one of them work.
	var wg sync.WaitGroup
	for _, s := range []*Service{first, second} {
		wg.Go(func() { s.cleaner.tick(t.Context()) })
	}
	wg.Wait()
	assert.Zero(t, countRows(deleted))
	assert.Equal(t, 2, countRows(live))
	assert.Equal(t, 1, countRows(0))

	t.Run("not again within the interval, on any server", func(t *testing.T) {
		insertLifecycles(t, sqlStore, deleted, "late-app")
		first.cleaner.tick(t.Context())
		second.cleaner.tick(t.Context())
		assert.Equal(t, 1, countRows(deleted))

		require.NoError(t, second.cleaner.clean(t.Context()))
		assert.Zero(t, countRows(deleted))
	})
}

// TestIntegrationOrgTables keeps migrations.OrgTables complete, so that the
// cleanup never misses a new Orbit table.
func TestIntegrationOrgTables(t *testing.T) {
	testutil.SkipIntegrationTestInShortMode(t)

	sqlStore, _ := newOrbitStore(t)
	metas, err := sqlStore.GetEngine().DBMetas()
	require.NoError(t, err)

	var want []string
	for _, table := range metas {
		if strings.HasPrefix(table.Name, "orbit_") && table.GetColumn("org_id") != nil {
			want = append(want, table.Name)
		}
	}
	got := make([]string, 0, len(migrations.OrgTables))
	for _, table := range migrations.OrgTables {
		got = append(got, table.Name)
	}
	assert.ElementsMatch(t, want, got, "add a table with an org_id column to migrations.OrgTables")
}
