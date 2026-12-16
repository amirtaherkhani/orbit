package orbit

import (
	"context"
	"encoding/json"
	"errors"
	"net/http"
	"os"
	"strings"
	"testing"
	"time"

	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/require"

	"github.com/grafana/grafana/pkg/api/routing"
	contextmodel "github.com/grafana/grafana/pkg/services/contexthandler/model"
	"github.com/grafana/grafana/pkg/services/user"
	"github.com/grafana/grafana/pkg/tests/testsuite"
	"github.com/grafana/grafana/pkg/web/webtest"
)

func TestMain(m *testing.M) {
	testsuite.Run(m)
}

func TestAPIVersionMatchesVersionFile(t *testing.T) {
	b, err := os.ReadFile("../../.orbit/VERSION")
	require.NoError(t, err)
	require.Equal(t, strings.TrimSpace(string(b)), APIVersion, "set APIVersion in pkg/orbit/orbit.go to .orbit/VERSION")
}

type fakeStore struct {
	rows      []AppLifecycle
	err       error
	gotOrgIDs []int64
}

func (f *fakeStore) listAppLifecycles(_ context.Context, orgID int64) ([]AppLifecycle, error) {
	f.gotOrgIDs = append(f.gotOrgIDs, orgID)
	return f.rows, f.err
}

func newTestServer(t *testing.T, fs *fakeStore) *webtest.Server {
	t.Helper()
	s := &Service{store: fs}
	rr := routing.NewRouteRegister()
	s.registerAPIEndpoints(rr)
	return webtest.NewServer(t, rr)
}

func TestGetInfo(t *testing.T) {
	accepted := "1.2.0"
	updated := time.Date(2026, 12, 16, 10, 0, 0, 0, time.UTC)

	t.Run("returns the API version and the apps of the caller's organisation", func(t *testing.T) {
		fs := &fakeStore{rows: []AppLifecycle{{OrgID: 2, PluginID: "acme-app", Status: "review", AcceptedVersion: &accepted, Updated: updated}}}
		server := newTestServer(t, fs)

		req := webtest.RequestWithSignedInUser(server.NewGetRequest("/api/orbit"), &user.SignedInUser{UserID: 1, OrgID: 2})
		resp, err := server.Send(req)
		require.NoError(t, err)
		t.Cleanup(func() { require.NoError(t, resp.Body.Close()) })

		require.Equal(t, http.StatusOK, resp.StatusCode)
		var body InfoResponse
		require.NoError(t, json.NewDecoder(resp.Body).Decode(&body))
		assert.Equal(t, APIVersion, body.APIVersion)
		require.Len(t, body.Apps, 1)
		assert.Equal(t, "acme-app", body.Apps[0].PluginID)
		assert.Equal(t, "review", body.Apps[0].Status)
		assert.Equal(t, &accepted, body.Apps[0].AcceptedVersion)
		assert.Equal(t, []int64{2}, fs.gotOrgIDs)
	})

	t.Run("returns an empty list, not null, when no app has a row", func(t *testing.T) {
		server := newTestServer(t, &fakeStore{})

		req := webtest.RequestWithSignedInUser(server.NewGetRequest("/api/orbit"), &user.SignedInUser{UserID: 1, OrgID: 1})
		resp, err := server.Send(req)
		require.NoError(t, err)
		t.Cleanup(func() { require.NoError(t, resp.Body.Close()) })

		require.Equal(t, http.StatusOK, resp.StatusCode)
		var raw map[string]json.RawMessage
		require.NoError(t, json.NewDecoder(resp.Body).Decode(&raw))
		assert.JSONEq(t, `[]`, string(raw["apps"]))
	})

	t.Run("answers 500 when the store fails", func(t *testing.T) {
		server := newTestServer(t, &fakeStore{err: errors.New("db down")})

		req := webtest.RequestWithSignedInUser(server.NewGetRequest("/api/orbit"), &user.SignedInUser{UserID: 1, OrgID: 1})
		resp, err := server.Send(req)
		require.NoError(t, err)
		t.Cleanup(func() { require.NoError(t, resp.Body.Close()) })

		assert.Equal(t, http.StatusInternalServerError, resp.StatusCode)
	})

	t.Run("answers 401 and reads nothing when nobody is signed in", func(t *testing.T) {
		fs := &fakeStore{}
		server := newTestServer(t, fs)

		req := webtest.RequestWithWebContext(server.NewGetRequest("/api/orbit"), &contextmodel.ReqContext{
			SignedInUser: &user.SignedInUser{},
			IsSignedIn:   false,
		})
		resp, err := server.Send(req)
		require.NoError(t, err)
		t.Cleanup(func() { require.NoError(t, resp.Body.Close()) })

		assert.Equal(t, http.StatusUnauthorized, resp.StatusCode)
		assert.Empty(t, fs.gotOrgIDs)
	})
}
