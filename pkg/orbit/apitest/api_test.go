// Package apitest tests Orbit's API in a running Grafana, over HTTP and with real users.
// It is a package of its own because it starts the whole server, which imports pkg/orbit.
package apitest

import (
	"cmp"
	"context"
	"database/sql"
	"encoding/json"
	"fmt"
	"net/http"
	"os"
	"testing"
	"time"

	_ "github.com/go-sql-driver/mysql"
	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/require"
	metav1 "k8s.io/apimachinery/pkg/apis/meta/v1"

	"github.com/grafana/grafana/pkg/infra/db"
	"github.com/grafana/grafana/pkg/orbit"
	"github.com/grafana/grafana/pkg/orbit/apis/orbit/v0alpha1"
	"github.com/grafana/grafana/pkg/plugins"
	"github.com/grafana/grafana/pkg/services/sqlstore/sqlutil"
	"github.com/grafana/grafana/pkg/tests/apis"
	"github.com/grafana/grafana/pkg/tests/testinfra"
	"github.com/grafana/grafana/pkg/tests/testsuite"
	"github.com/grafana/grafana/pkg/util/testutil"
)

const (
	groupVersion = "/apis/apps.orbit-lab.dev/v0alpha1"
	org1Apps     = groupVersion + "/namespaces/default/applifecycles"
)

func TestMain(m *testing.M) {
	if err := createMySQLLogin(); err != nil {
		fmt.Fprintln(os.Stderr, "apitest: create the MySQL login:", err)
		os.Exit(1)
	}
	testsuite.Run(m)
}

// createMySQLLogin creates the login that a test server uses on MySQL
// (pkg/services/sqlstore/sqlutil). Grafana's own test database has it
// (devenv/docker/blocks/mysql_tests); Orbit's CI starts MySQL with root only.
func createMySQLLogin() error {
	if os.Getenv("GRAFANA_TEST_DB") != "mysql" {
		return nil
	}
	conn, err := sql.Open("mysql", fmt.Sprintf("root:rootpass@tcp(%s:%s)/",
		cmp.Or(os.Getenv("MYSQL_HOST"), "localhost"), cmp.Or(os.Getenv("MYSQL_PORT"), "3306")))
	if err != nil {
		return err
	}
	defer func() { _ = conn.Close() }()
	for _, q := range []string{
		"CREATE USER IF NOT EXISTS 'grafana'@'%' IDENTIFIED BY 'password'",
		"GRANT ALL PRIVILEGES ON grafana_tests.* TO 'grafana'@'%'",
	} {
		if _, err := conn.Exec(q); err != nil {
			return err
		}
	}
	return nil
}

// newHelper starts Grafana. On MySQL and PostgreSQL the test servers share one database,
// where Grafana empties the tables between tests, orbit_migration_log included. Orbit
// would then find tables that no log explains, so remove them first.
func newHelper(t *testing.T, opts testinfra.GrafanaOpts) *apis.K8sTestHelper {
	t.Helper()
	if sqlutil.GetTestDBType() != "sqlite3" { // SQLite gets a new file for each server
		dropOrbitTables(t)
	}
	return apis.NewK8sTestHelper(t, opts)
}

func dropOrbitTables(t *testing.T) {
	t.Helper()
	testDB, err := sqlutil.GetTestDB(sqlutil.GetTestDBType())
	require.NoError(t, err)
	conn, err := sql.Open(testDB.DriverName, testDB.ConnStr)
	require.NoError(t, err)
	defer func() { _ = conn.Close() }()

	// MySQL calls the database a schema; PostgreSQL has its tables in "public".
	rows, err := conn.Query("SELECT table_name FROM information_schema.tables WHERE table_name LIKE 'orbit%'" +
		" AND table_schema IN ('public', '" + testDB.Database + "')")
	require.NoError(t, err)
	defer func() { _ = rows.Close() }()
	var tables []string
	for rows.Next() {
		var name string
		require.NoError(t, rows.Scan(&name))
		tables = append(tables, name)
	}
	require.NoError(t, rows.Err())
	for _, name := range tables {
		_, err := conn.Exec("DROP TABLE " + name)
		require.NoError(t, err)
	}
}

type any1 = map[string]any

func call[T any](h *apis.K8sTestHelper, user apis.User, method, path, body string) apis.K8sResponse[T] {
	p := apis.RequestParams{User: user, Method: method, Path: path}
	if body != "" {
		p.Body, p.ContentType = []byte(body), "application/json"
	}
	return apis.DoRequest(h, p, new(T))
}

func code(h *apis.K8sTestHelper, user apis.User, method, path, body string) int {
	return call[any1](h, user, method, path, body).Response.StatusCode
}

func insertRows(t *testing.T, h *apis.K8sTestHelper, rows ...*orbit.AppLifecycle) {
	t.Helper()
	require.NoError(t, h.GetEnv().SQLStore.WithDbSession(t.Context(), func(sess *db.Session) error {
		for _, r := range rows {
			if _, err := sess.Insert(r); err != nil {
				return err
			}
		}
		return nil
	}))
}

func readRow(t *testing.T, h *apis.K8sTestHelper, orgID int64, pluginID string) orbit.AppLifecycle {
	t.Helper()
	var row orbit.AppLifecycle
	require.NoError(t, h.GetEnv().SQLStore.WithDbSession(t.Context(), func(sess *db.Session) error {
		ok, err := sess.Where("org_id = ? AND plugin_id = ?", orgID, pluginID).Get(&row)
		require.True(t, ok)
		return err
	}))
	return row
}

// requireOnlyInOrbitsTable fails when Grafana's unified storage holds anything of Orbit's (OD38).
func requireOnlyInOrbitsTable(t *testing.T, h *apis.K8sTestHelper, wantRows int64) {
	t.Helper()
	require.NoError(t, h.GetEnv().SQLStore.WithDbSession(t.Context(), func(sess *db.Session) error {
		n, err := sess.Table("orbit_app_lifecycle").Count()
		require.NoError(t, err)
		require.Equal(t, wantRows, n, "rows in orbit_app_lifecycle")
		for _, table := range []string{"resource", "resource_history", "resource_version"} {
			n, err := sess.Table(table).Where(h.GetEnv().SQLStore.Quote("group")+" = ?", v0alpha1.APIGroup).Count()
			require.NoError(t, err)
			require.Zero(t, n, "Orbit's data is in Grafana's table %s", table)
		}
		return nil
	}))
}

func TestIntegrationAPI(t *testing.T) {
	testutil.SkipIntegrationTestInShortMode(t)

	h := newHelper(t, testinfra.GrafanaOpts{
		DisableAnonymous:       true,
		APIServerRuntimeConfig: "apps.orbit-lab.dev/v0alpha1=true",
	})
	for _, id := range []string{"acme-app", "beta-app"} {
		require.NoError(t, h.GetEnv().PluginRegistry.Add(t.Context(), &plugins.Plugin{
			JSONData: plugins.JSONData{ID: id, Name: id, Type: plugins.TypeApp, Info: plugins.Info{Version: "1.2.0"}},
		}))
		// The stub has nothing that Grafana could unload when the server stops.
		t.Cleanup(func() { _ = h.GetEnv().PluginRegistry.Remove(context.WithoutCancel(t.Context()), id, "1.2.0") })
	}
	orgB := h.OrgB.Admin.Identity.GetOrgID()
	orgBApps := groupVersion + "/namespaces/" + h.Namespacer(orgB) + "/applifecycles"
	then := time.Date(2026, 12, 1, 10, 0, 0, 0, time.UTC)
	insertRows(t, h,
		&orbit.AppLifecycle{OrgID: 1, PluginID: "acme-app", Status: "review", Created: then, Updated: then},
		&orbit.AppLifecycle{OrgID: 1, PluginID: "beta-app", Status: "setup", Created: then, Updated: then},
		&orbit.AppLifecycle{OrgID: orgB, PluginID: "acme-app", Status: "review", Created: then, Updated: then},
	)

	t.Run("API info lists the resource and its routes", func(t *testing.T) {
		rsp := call[metav1.APIResourceList](h, h.Org1.Viewer, http.MethodGet, groupVersion, "")
		require.Equal(t, http.StatusOK, rsp.Response.StatusCode)
		verbs := map[string][]string{}
		for _, r := range rsp.Result.APIResources {
			verbs[r.Name] = r.Verbs
		}
		assert.Len(t, verbs, 3)
		assert.Contains(t, verbs["applifecycles"], "list")
		assert.NotContains(t, verbs["applifecycles"], "watch")
		assert.Equal(t, []string{"get"}, verbs["applifecycles/status"], "the status is read-only")
		assert.Contains(t, verbs, "applifecycles/accept")
	})

	t.Run("OpenAPI describes the routes", func(t *testing.T) {
		rsp := call[struct{ Paths map[string]any1 }](h, h.Org1.Viewer, http.MethodGet, "/openapi/v3"+groupVersion, "")
		require.Equal(t, http.StatusOK, rsp.Response.StatusCode)
		one := groupVersion + "/namespaces/{namespace}/applifecycles/{name}"
		assert.Contains(t, rsp.Result.Paths[groupVersion+"/namespaces/{namespace}/applifecycles"], "get")
		assert.Contains(t, rsp.Result.Paths[one], "get")
		assert.Contains(t, rsp.Result.Paths[one+"/accept"], "post")
	})

	t.Run("a Viewer reads the apps of their own organisation", func(t *testing.T) {
		list := call[v0alpha1.AppLifecycleList](h, h.Org1.Viewer, http.MethodGet, org1Apps, "")
		require.Equal(t, http.StatusOK, list.Response.StatusCode, string(list.Body))
		require.Len(t, list.Result.Items, 2)
		assert.Equal(t, "acme-app", list.Result.Items[0].Name)
		assert.Equal(t, "default", list.Result.Items[0].Namespace)
		assert.Equal(t, "review", list.Result.Items[0].Status.State)
		assert.Equal(t, "beta-app", list.Result.Items[1].Name)

		one := call[v0alpha1.AppLifecycle](h, h.Org1.Viewer, http.MethodGet, org1Apps+"/beta-app", "")
		require.Equal(t, http.StatusOK, one.Response.StatusCode)
		assert.Equal(t, "AppLifecycle", one.Result.Kind)
		assert.Equal(t, "apps.orbit-lab.dev/v0alpha1", one.Result.APIVersion)
		assert.Equal(t, "setup", one.Result.Status.State)
		assert.True(t, then.Equal(one.Result.CreationTimestamp.Time), one.Result.CreationTimestamp)

		assert.Equal(t, http.StatusOK, code(h, h.Org1.Viewer, http.MethodGet, org1Apps+"/beta-app/status", ""))
		assert.Equal(t, http.StatusNotFound, code(h, h.Org1.Viewer, http.MethodGet, org1Apps+"/no-such-app", ""))
	})

	t.Run("organisations are separate", func(t *testing.T) {
		list := call[v0alpha1.AppLifecycleList](h, h.OrgB.Viewer, http.MethodGet, orgBApps, "")
		require.Equal(t, http.StatusOK, list.Response.StatusCode, string(list.Body))
		require.Len(t, list.Result.Items, 1)
		assert.Equal(t, h.Namespacer(orgB), list.Result.Items[0].Namespace)

		assert.Equal(t, http.StatusForbidden, code(h, h.OrgB.Admin, http.MethodGet, org1Apps, ""))
		assert.Equal(t, http.StatusForbidden, code(h, h.OrgB.Admin, http.MethodGet, org1Apps+"/acme-app", ""))
		assert.Equal(t, http.StatusForbidden, code(h, h.OrgB.Admin, http.MethodPost, org1Apps+"/acme-app/accept", `{"version":"1.2.0"}`))
	})

	t.Run("no role reads nothing, and signed out is 401", func(t *testing.T) {
		assert.Equal(t, http.StatusForbidden, code(h, h.Org1.None, http.MethodGet, org1Apps, ""))
		assert.Equal(t, http.StatusUnauthorized, code(h, apis.User{}, http.MethodGet, org1Apps, ""))
		assert.Equal(t, http.StatusUnauthorized, code(h, apis.User{}, http.MethodPost, org1Apps+"/acme-app/accept", `{"version":"1.2.0"}`))
	})

	t.Run("a Viewer and an Editor can't accept an app", func(t *testing.T) {
		for _, u := range []apis.User{h.Org1.Viewer, h.Org1.Editor} {
			assert.Equal(t, http.StatusForbidden, code(h, u, http.MethodPost, org1Apps+"/acme-app/accept", `{"version":"1.2.0"}`))
		}
	})

	t.Run("requests that break a rule change nothing", func(t *testing.T) {
		for _, tt := range []struct {
			app, body string
			want      int
		}{
			{"acme-app", `{"version":"1.1.0"}`, http.StatusConflict}, // not the version Grafana runs
			{"beta-app", `{"version":"1.2.0"}`, http.StatusConflict}, // not in review
			{"acme-app", `{}`, http.StatusBadRequest},
			{"acme-app", `not json`, http.StatusBadRequest},
			{"no-such-app", `{"version":"1.2.0"}`, http.StatusNotFound},
		} {
			rsp := call[metav1.Status](h, h.Org1.Admin, http.MethodPost, org1Apps+"/"+tt.app+"/accept", tt.body)
			assert.Equal(t, tt.want, rsp.Response.StatusCode, "%s %s: %s", tt.app, tt.body, rsp.Body)
			require.NotNil(t, rsp.Status, "a Kubernetes status error")
		}
		assert.Equal(t, "review", readRow(t, h, 1, "acme-app").Status)
		assert.Equal(t, "setup", readRow(t, h, 1, "beta-app").Status)
	})

	t.Run("nobody writes the resource itself", func(t *testing.T) {
		app, err := json.Marshal(v0alpha1.AppLifecycle{
			TypeMeta:   metav1.TypeMeta{APIVersion: "apps.orbit-lab.dev/v0alpha1", Kind: "AppLifecycle"},
			ObjectMeta: metav1.ObjectMeta{Name: "acme-app", Namespace: "default"},
			Status:     v0alpha1.AppLifecycleStatus{State: "enabled"},
		})
		require.NoError(t, err)
		for _, r := range []struct{ method, path string }{
			{http.MethodPost, org1Apps},
			{http.MethodPut, org1Apps + "/acme-app"},
			{http.MethodPatch, org1Apps + "/acme-app"},
			{http.MethodDelete, org1Apps + "/acme-app"},
			{http.MethodDelete, org1Apps},
			{http.MethodPut, org1Apps + "/acme-app/status"},
			{http.MethodPatch, org1Apps + "/acme-app/status"},
		} {
			got := code(h, h.Org1.Admin, r.method, r.path, string(app))
			assert.Contains(t, []int{http.StatusForbidden, http.StatusMethodNotAllowed}, got, "%s %s", r.method, r.path)
		}
		requireOnlyInOrbitsTable(t, h, 3)
		assert.Equal(t, "review", readRow(t, h, 1, "acme-app").Status)
	})

	t.Run("an Admin accepts an app, once", func(t *testing.T) {
		rsp := call[v0alpha1.CreateAcceptResponse](h, h.Org1.Admin, http.MethodPost, org1Apps+"/acme-app/accept", `{"version":"1.2.0"}`)
		require.Equal(t, http.StatusOK, rsp.Response.StatusCode, string(rsp.Body))
		assert.Equal(t, "setup", rsp.Result.State)
		assert.Equal(t, "1.2.0", rsp.Result.AcceptedVersion)

		row := readRow(t, h, 1, "acme-app")
		adminID, err := h.Org1.Admin.Identity.GetInternalID()
		require.NoError(t, err)
		assert.Equal(t, "setup", row.Status)
		assert.Equal(t, &adminID, row.AcceptedBy)
		assert.Equal(t, "1.2.0", *row.AcceptedVersion)
		assert.True(t, rsp.Result.AcceptedAt.Equal(*row.AcceptedAt))

		one := call[v0alpha1.AppLifecycle](h, h.Org1.Viewer, http.MethodGet, org1Apps+"/acme-app", "")
		assert.Equal(t, "setup", one.Result.Status.State)
		require.NotNil(t, one.Result.Status.AcceptedAt)
		assert.True(t, rsp.Result.AcceptedAt.Equal(*one.Result.Status.AcceptedAt))

		assert.Equal(t, http.StatusConflict, code(h, h.Org1.Admin, http.MethodPost, org1Apps+"/acme-app/accept", `{"version":"1.2.0"}`))
		assert.Equal(t, "review", readRow(t, h, orgB, "acme-app").Status, "the other organisation doesn't change")
	})

	requireOnlyInOrbitsTable(t, h, 3)

	t.Run("the first wiring route is gone", func(t *testing.T) {
		assert.Equal(t, http.StatusNotFound, code(h, h.Org1.Admin, http.MethodGet, "/api/orbit", ""))
	})
}

func TestIntegrationAPIIsOffByDefault(t *testing.T) {
	testutil.SkipIntegrationTestInShortMode(t)

	h := newHelper(t, testinfra.GrafanaOpts{DisableAnonymous: true})
	now := time.Now().UTC().Truncate(time.Second)
	insertRows(t, h, &orbit.AppLifecycle{OrgID: 1, PluginID: "acme-app", Status: "review", Created: now, Updated: now})

	assert.Equal(t, http.StatusNotFound, code(h, h.Org1.Admin, http.MethodGet, org1Apps, ""))
	assert.Equal(t, http.StatusNotFound, code(h, h.Org1.Admin, http.MethodGet, org1Apps+"/acme-app", ""))
	assert.Equal(t, http.StatusNotFound, code(h, h.Org1.Admin, http.MethodPost, org1Apps+"/acme-app/accept", `{"version":"1.2.0"}`))
	assert.Equal(t, "review", readRow(t, h, 1, "acme-app").Status)
	requireOnlyInOrbitsTable(t, h, 1)

	info := call[metav1.APIResourceList](h, h.Org1.Admin, http.MethodGet, groupVersion, "")
	assert.Empty(t, info.Result.APIResources, string(info.Body))
}
