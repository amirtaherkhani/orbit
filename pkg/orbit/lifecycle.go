package orbit

import (
	"context"
	"errors"
	"time"
)

// Lifecycle states of an app, as stored in orbit_app_lifecycle.status
// (.orbit/docs/ARCHITECTURE.md section 10.9). Only the states that code acts on
// are listed here.
const (
	// statusReview: the checks passed and an administrator has to accept the app.
	statusReview = "review"
	// statusSetup: the app is accepted and has to be configured.
	statusSetup = "setup"
)

var (
	errAppNotFound = errors.New("orbit has no lifecycle for this app in this organization")
	// errNotInReview: only an app that waits for a review can be accepted.
	errNotInReview = errors.New("the app is not waiting for a review")
	// errPluginNotLoaded: this server doesn't run the plugin, so it can't tell which version is accepted.
	errPluginNotLoaded = errors.New("the plugin is not loaded on this server")
	// errOtherVersion: the plugin changed after the review, or before this server restarted.
	errOtherVersion = errors.New("the reviewed version is not the version Grafana runs")
)

// lifecycleService holds the rules of the app lifecycle. The API (grafana_api.go)
// only translates between it and Grafana's resource format.
type lifecycleService struct {
	store   lifecycleStore
	plugins pluginReader
	now     func() time.Time
}

type lifecycleStore interface {
	listAppLifecycles(ctx context.Context, orgID int64) ([]AppLifecycle, error)
	// getAppLifecycle returns errAppNotFound when the organisation has no row for the plugin.
	getAppLifecycle(ctx context.Context, orgID int64, pluginID string) (*AppLifecycle, error)
	// acceptAppLifecycle stores the acceptance and the new status of row, only while the
	// stored status is still statusReview. It reports whether it changed the row.
	acceptAppLifecycle(ctx context.Context, row *AppLifecycle) (bool, error)
}

func (s *lifecycleService) list(ctx context.Context, orgID int64) ([]AppLifecycle, error) {
	return s.store.listAppLifecycles(ctx, orgID)
}

func (s *lifecycleService) get(ctx context.Context, orgID int64, pluginID string) (*AppLifecycle, error) {
	return s.store.getAppLifecycle(ctx, orgID, pluginID)
}

// accept records that a user accepted the reviewed version of an app, and moves the
// app from review to setup. userID is nil for a caller that has no row in Grafana's
// user table.
func (s *lifecycleService) accept(ctx context.Context, orgID int64, pluginID, version string, userID *int64) (*AppLifecycle, error) {
	row, err := s.store.getAppLifecycle(ctx, orgID, pluginID)
	if err != nil {
		return nil, err
	}
	if row.Status != statusReview {
		return nil, errNotInReview
	}
	loaded, ok := s.plugins.version(ctx, pluginID)
	if !ok {
		return nil, errPluginNotLoaded
	}
	if loaded != version {
		return nil, errOtherVersion
	}

	// Databases keep a DATETIME to the second, so the answer shows what is stored.
	now := s.now().UTC().Truncate(time.Second)
	row.Status = statusSetup
	row.AcceptedBy = userID
	row.AcceptedAt = &now
	row.AcceptedVersion = &version
	row.Updated = now
	changed, err := s.store.acceptAppLifecycle(ctx, row)
	if err != nil {
		return nil, err
	}
	if !changed {
		// Someone else moved the app on between the read and the write.
		return nil, errNotInReview
	}
	return row, nil
}
