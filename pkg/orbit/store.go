package orbit

import (
	"context"
	"strings"
	"time"

	"github.com/grafana/grafana/pkg/infra/db"
)

// AppLifecycle is one row of orbit_app_lifecycle: where one app stands in one
// organisation. Nullable columns are pointers. The quotes around created and updated
// make them plain columns: without them, xorm writes its own time into them.
type AppLifecycle struct {
	ID              int64      `xorm:"pk autoincr 'id'"`
	OrgID           int64      `xorm:"org_id"`
	PluginID        string     `xorm:"plugin_id"`
	Status          string     `xorm:"status"`
	AcceptedBy      *int64     `xorm:"accepted_by"`
	AcceptedAt      *time.Time `xorm:"accepted_at"`
	AcceptedVersion *string    `xorm:"accepted_version"`
	SchemaVersion   *string    `xorm:"schema_version"`
	Created         time.Time  `xorm:"'created'"`
	Updated         time.Time  `xorm:"'updated'"`
}

// TableName tells xorm which table AppLifecycle maps to.
func (AppLifecycle) TableName() string { return "orbit_app_lifecycle" }

type sqlStoreImpl struct {
	db db.DB
}

var _ lifecycleStore = (*sqlStoreImpl)(nil)

// listAppLifecycles returns the lifecycle rows of one organisation, ordered by plugin ID.
func (s *sqlStoreImpl) listAppLifecycles(ctx context.Context, orgID int64) ([]AppLifecycle, error) {
	rows := make([]AppLifecycle, 0)
	err := s.db.WithDbSession(ctx, func(sess *db.Session) error {
		return sess.Where("org_id = ?", orgID).OrderBy("plugin_id").Find(&rows)
	})
	return rows, err
}

// getAppLifecycle implements lifecycleStore.
func (s *sqlStoreImpl) getAppLifecycle(ctx context.Context, orgID int64, pluginID string) (*AppLifecycle, error) {
	var row AppLifecycle
	var found bool
	err := s.db.WithDbSession(ctx, func(sess *db.Session) error {
		var err error
		found, err = sess.Where("org_id = ? AND plugin_id = ?", orgID, pluginID).Get(&row)
		return err
	})
	if err != nil {
		return nil, err
	}
	// MySQL compares text without case, the other databases with it.
	if !found || row.PluginID != pluginID {
		return nil, errAppNotFound
	}
	return &row, nil
}

// acceptAppLifecycle implements lifecycleStore. It is one statement, so two requests at
// the same time can't both accept the app.
func (s *sqlStoreImpl) acceptAppLifecycle(ctx context.Context, row *AppLifecycle) (bool, error) {
	var changed int64
	err := s.db.WithDbSession(ctx, func(sess *db.Session) error {
		var err error
		changed, err = sess.Where("id = ? AND status = ?", row.ID, statusReview).
			Cols("status", "accepted_by", "accepted_at", "accepted_version", "updated").
			Update(row)
		return err
	})
	return changed > 0, err
}

// orgIDsInUse implements orphanStore.
func (s *sqlStoreImpl) orgIDsInUse(ctx context.Context, table string) ([]int64, error) {
	var ids []int64
	err := s.db.WithDbSession(ctx, func(sess *db.Session) error {
		return sess.Table(table).Distinct("org_id").Find(&ids)
	})
	return ids, err
}

// rowIDsOfOrg implements orphanStore.
func (s *sqlStoreImpl) rowIDsOfOrg(ctx context.Context, table string, orgID int64, limit int) ([]int64, error) {
	var ids []int64
	err := s.db.WithDbSession(ctx, func(sess *db.Session) error {
		return sess.Table(table).Cols("id").Where("org_id = ?", orgID).OrderBy("id").Limit(limit).Find(&ids)
	})
	return ids, err
}

// deleteRows implements orphanStore.
func (s *sqlStoreImpl) deleteRows(ctx context.Context, table string, ids []int64) (int64, error) {
	if len(ids) == 0 {
		return 0, nil
	}
	args := make([]any, 0, len(ids)+1)
	args = append(args, "DELETE FROM "+s.db.Quote(table)+" WHERE id IN (?"+strings.Repeat(",?", len(ids)-1)+")")
	for _, id := range ids {
		args = append(args, id)
	}
	var deleted int64
	err := s.db.WithDbSession(ctx, func(sess *db.Session) error {
		res, err := sess.Exec(args...)
		if err != nil {
			return err
		}
		deleted, err = res.RowsAffected()
		return err
	})
	return deleted, err
}
