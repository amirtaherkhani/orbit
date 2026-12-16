package orbit

import (
	"context"
	"time"

	"github.com/grafana/grafana/pkg/infra/db"
)

// AppLifecycle is one row of orbit_app_lifecycle: where one app stands in one
// organisation. Nullable columns are pointers.
type AppLifecycle struct {
	ID              int64      `xorm:"pk autoincr 'id'"`
	OrgID           int64      `xorm:"org_id"`
	PluginID        string     `xorm:"plugin_id"`
	Status          string     `xorm:"status"`
	AcceptedBy      *int64     `xorm:"accepted_by"`
	AcceptedAt      *time.Time `xorm:"accepted_at"`
	AcceptedVersion *string    `xorm:"accepted_version"`
	SchemaVersion   *string    `xorm:"schema_version"`
	Created         time.Time  `xorm:"created"`
	Updated         time.Time  `xorm:"updated"`
}

// TableName tells xorm which table AppLifecycle maps to.
func (AppLifecycle) TableName() string { return "orbit_app_lifecycle" }

type store interface {
	listAppLifecycles(ctx context.Context, orgID int64) ([]AppLifecycle, error)
}

type sqlStoreImpl struct {
	db db.DB
}

// listAppLifecycles returns the lifecycle rows of one organisation, ordered by plugin ID.
func (s *sqlStoreImpl) listAppLifecycles(ctx context.Context, orgID int64) ([]AppLifecycle, error) {
	rows := make([]AppLifecycle, 0)
	err := s.db.WithDbSession(ctx, func(sess *db.Session) error {
		return sess.Where("org_id = ?", orgID).OrderBy("plugin_id").Find(&rows)
	})
	return rows, err
}
