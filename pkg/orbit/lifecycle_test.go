package orbit

import (
	"context"
	"testing"
	"time"

	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/require"

	"github.com/grafana/grafana/pkg/infra/db"
	"github.com/grafana/grafana/pkg/util/testutil"
)

type fakeLifecycleStore struct {
	row      *AppLifecycle
	accepted *AppLifecycle
	// movedOn: another request changed the status between the read and the write.
	movedOn bool
}

func (f *fakeLifecycleStore) listAppLifecycles(context.Context, int64) ([]AppLifecycle, error) {
	return nil, nil
}

func (f *fakeLifecycleStore) getAppLifecycle(_ context.Context, orgID int64, pluginID string) (*AppLifecycle, error) {
	if f.row == nil || f.row.OrgID != orgID || f.row.PluginID != pluginID {
		return nil, errAppNotFound
	}
	row := *f.row
	return &row, nil
}

func (f *fakeLifecycleStore) acceptAppLifecycle(_ context.Context, row *AppLifecycle) (bool, error) {
	if f.movedOn {
		return false, nil
	}
	f.accepted = row
	return true, nil
}

type fakePlugins map[string]string

func (f fakePlugins) version(_ context.Context, pluginID string) (string, bool) {
	v, ok := f[pluginID]
	return v, ok
}

func TestAccept(t *testing.T) {
	now := time.Date(2026, 12, 29, 10, 0, 0, 123456789, time.UTC)
	userID := int64(7)
	tests := []struct {
		name    string
		row     *AppLifecycle
		plugins fakePlugins
		version string
		movedOn bool
		wantErr error
	}{
		{name: "the reviewed version runs", row: &AppLifecycle{Status: statusReview}, plugins: fakePlugins{"acme-app": "1.2.0"}, version: "1.2.0"},
		{name: "no row in this organisation", plugins: fakePlugins{"acme-app": "1.2.0"}, version: "1.2.0", wantErr: errAppNotFound},
		{name: "the app is already accepted", row: &AppLifecycle{Status: statusSetup}, plugins: fakePlugins{"acme-app": "1.2.0"}, version: "1.2.0", wantErr: errNotInReview},
		{name: "the plugin was updated after the review", row: &AppLifecycle{Status: statusReview}, plugins: fakePlugins{"acme-app": "1.3.0"}, version: "1.2.0", wantErr: errOtherVersion},
		{name: "this server doesn't run the plugin", row: &AppLifecycle{Status: statusReview}, plugins: fakePlugins{}, version: "1.2.0", wantErr: errPluginNotLoaded},
		{name: "another request was first", row: &AppLifecycle{Status: statusReview}, plugins: fakePlugins{"acme-app": "1.2.0"}, version: "1.2.0", movedOn: true, wantErr: errNotInReview},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			if tt.row != nil {
				tt.row.OrgID, tt.row.PluginID = 2, "acme-app"
			}
			fs := &fakeLifecycleStore{row: tt.row, movedOn: tt.movedOn}
			s := &lifecycleService{store: fs, plugins: tt.plugins, now: func() time.Time { return now }}

			got, err := s.accept(t.Context(), 2, "acme-app", tt.version, &userID)
			if tt.wantErr != nil {
				require.ErrorIs(t, err, tt.wantErr)
				assert.Nil(t, fs.accepted, "a refused request must not write")
				return
			}
			require.NoError(t, err)
			assert.Same(t, fs.accepted, got)
			second := now.Truncate(time.Second)
			assert.Equal(t, statusSetup, got.Status)
			assert.Equal(t, &userID, got.AcceptedBy)
			assert.Equal(t, &second, got.AcceptedAt)
			assert.Equal(t, "1.2.0", *got.AcceptedVersion)
			assert.Equal(t, second, got.Updated)
		})
	}
}

func TestIntegrationAcceptAppLifecycle(t *testing.T) {
	testutil.SkipIntegrationTestInShortMode(t)

	sqlStore, _ := newOrbitStore(t)
	s := &sqlStoreImpl{db: sqlStore}
	created := time.Now().UTC().Truncate(time.Second).Add(-time.Hour)
	require.NoError(t, sqlStore.WithDbSession(t.Context(), func(sess *db.Session) error {
		_, err := sess.Insert(
			&AppLifecycle{OrgID: 1, PluginID: "acme-app", Status: statusReview, Created: created, Updated: created},
			&AppLifecycle{OrgID: 2, PluginID: "acme-app", Status: statusReview, Created: created, Updated: created})
		return err
	}))

	_, err := s.getAppLifecycle(t.Context(), 1, "other-app")
	require.ErrorIs(t, err, errAppNotFound)
	_, err = s.getAppLifecycle(t.Context(), 3, "acme-app")
	require.ErrorIs(t, err, errAppNotFound)
	_, err = s.getAppLifecycle(t.Context(), 1, "Acme-App")
	require.ErrorIs(t, err, errAppNotFound, "plugin IDs are compared with case on every database")

	// Two requests read the row in review; only the first write counts.
	lifecycles := &lifecycleService{store: s, plugins: fakePlugins{"acme-app": "1.2.0"}, now: time.Now}
	stale, err := s.getAppLifecycle(t.Context(), 1, "acme-app")
	require.NoError(t, err)
	userID := int64(7)
	accepted, err := lifecycles.accept(t.Context(), 1, "acme-app", "1.2.0", &userID)
	require.NoError(t, err)
	stale.Status = statusSetup
	changed, err := s.acceptAppLifecycle(t.Context(), stale)
	require.NoError(t, err)
	assert.False(t, changed)

	got, err := s.getAppLifecycle(t.Context(), 1, "acme-app")
	require.NoError(t, err)
	assert.Equal(t, statusSetup, got.Status)
	assert.Equal(t, &userID, got.AcceptedBy)
	assert.Equal(t, "1.2.0", *got.AcceptedVersion)
	assert.True(t, accepted.AcceptedAt.Equal(*got.AcceptedAt), "stored %v, answered %v", got.AcceptedAt, accepted.AcceptedAt)
	assert.True(t, created.Equal(got.Created), "created %v, want %v", got.Created, created)
	assert.True(t, accepted.Updated.Equal(got.Updated))

	other, err := s.getAppLifecycle(t.Context(), 2, "acme-app")
	require.NoError(t, err)
	assert.Equal(t, statusReview, other.Status, "the same app in another organisation doesn't change")
	assert.Nil(t, other.AcceptedBy)

	// A caller without a row in the user table leaves accepted_by empty.
	_, err = lifecycles.accept(t.Context(), 2, "acme-app", "1.2.0", nil)
	require.NoError(t, err)
	other, err = s.getAppLifecycle(t.Context(), 2, "acme-app")
	require.NoError(t, err)
	assert.Nil(t, other.AcceptedBy)
	assert.Equal(t, statusSetup, other.Status)
}
