package orbit

import (
	"context"
	"errors"
	"fmt"
	"slices"
	"time"

	"github.com/grafana/grafana/pkg/infra/log"
	"github.com/grafana/grafana/pkg/orbit/migrations"
	"github.com/grafana/grafana/pkg/setting"
)

// This file is the job that removes Orbit's orphan rows: rows whose Grafana
// organisation was deleted (.orbit/docs/MIGRATIONS.md, section 5). It works like
// Grafana's own folder clean-up, pkg/services/folderreconcile: a ticker, and
// Grafana's server lock so that one replica runs it at a time.
//
// It deletes data, so it removes a row only when Grafana itself says that the
// organisation does not exist. Everything else keeps the row: an error, an empty
// list of organisations, or an organisation that is only missing from the list.
//
// Rows of an uninstalled plugin stay (owner, 2026-12-28): Grafana keeps its
// plugin settings too, and a server only knows the plugins it loaded itself, so
// a missing plugin is no proof that it was uninstalled. A deleted user in
// accepted_by keeps the row as well.

const (
	// cleanupLockName is this job's row in Grafana's server_lock table.
	cleanupLockName = "orbit orphan cleanup"
	cleanupInterval = time.Hour
	// cleanupTimeoutMargin ends a run before another replica may start one.
	cleanupTimeoutMargin = 5 * time.Second
	// cleanupBatchSize is how many rows one DELETE removes, so that no
	// statement holds its locks for long.
	cleanupBatchSize = 100
)

// errNoOrgs stops a run: Grafana always has an organisation, so an empty list
// means that something is wrong with the answer.
var errNoOrgs = errors.New("grafana returned no organizations, so nothing was removed")

// serverLock is the part of serverlock.ServerLockService that the job uses.
type serverLock interface {
	LockAndExecute(ctx context.Context, actionName string, maxInterval time.Duration, fn func(ctx context.Context)) error
}

type orphanStore interface {
	// orgIDsInUse returns the organisations that the table has rows for.
	orgIDsInUse(ctx context.Context, table string) ([]int64, error)
	// rowIDsOfOrg returns the IDs of at most limit rows of one organisation.
	rowIDsOfOrg(ctx context.Context, table string, orgID int64, limit int) ([]int64, error)
	// deleteRows deletes rows by ID and returns how many it deleted.
	deleteRows(ctx context.Context, table string, ids []int64) (int64, error)
}

type orphanCleaner struct {
	enabled bool
	tables  []string
	store   orphanStore
	orgs    orgReader
	lock    serverLock
	log     log.Logger
}

func newOrphanCleaner(cfg *setting.Cfg, store orphanStore, orgs orgReader, lock serverLock) *orphanCleaner {
	tables := make([]string, 0, len(migrations.OrgTables))
	for _, t := range migrations.OrgTables {
		tables = append(tables, t.Name)
	}
	return &orphanCleaner{
		enabled: cfg.SectionWithEnvOverrides("orbit").Key("orphan_cleanup_enabled").MustBool(true),
		tables:  tables,
		store:   store,
		orgs:    orgs,
		lock:    lock,
		log:     log.New("orbit.cleanup"),
	}
}

// run cleans up once at start-up and then every cleanupInterval, until ctx ends.
func (c *orphanCleaner) run(ctx context.Context) error {
	c.tick(ctx)
	ticker := time.NewTicker(cleanupInterval)
	defer ticker.Stop()
	for {
		select {
		case <-ticker.C:
			c.tick(ctx)
		case <-ctx.Done():
			return ctx.Err()
		}
	}
}

// tick runs the job unless a replica started it less than cleanupInterval ago.
func (c *orphanCleaner) tick(ctx context.Context) {
	err := c.lock.LockAndExecute(ctx, cleanupLockName, cleanupInterval, func(ctx context.Context) {
		ctx, cancel := context.WithTimeout(ctx, cleanupInterval-cleanupTimeoutMargin)
		defer cancel()
		if err := c.clean(ctx); err != nil {
			c.log.Error("Failed to clean up Orbit rows of deleted organizations", "error", err)
		}
	})
	if err != nil {
		c.log.Error("Failed to lock and execute the cleanup of Orbit rows", "error", err)
	}
}

// clean removes the rows of deleted organisations from every table. A failure
// in one organisation or table does not stop the others.
func (c *orphanCleaner) clean(ctx context.Context) error {
	var errs []error
	for _, table := range c.tables {
		if err := c.cleanTable(ctx, table); err != nil {
			errs = append(errs, fmt.Errorf("%s: %w", table, err))
		}
	}
	return errors.Join(errs...)
}

func (c *orphanCleaner) cleanTable(ctx context.Context, table string) error {
	// The rows first, the organisations after: an organisation created in between
	// is then in the list.
	inUse, err := c.store.orgIDsInUse(ctx, table)
	if err != nil {
		return fmt.Errorf("list the organizations in use: %w", err)
	}
	// Grafana's organisations start at 1. Its tables use 0 for "no organisation".
	inUse = slices.DeleteFunc(inUse, func(orgID int64) bool { return orgID < 1 })
	if len(inUse) == 0 {
		return nil
	}
	existing, err := c.orgs.ids(ctx)
	if err != nil {
		return fmt.Errorf("list Grafana's organizations: %w", err)
	}
	if len(existing) == 0 {
		return errNoOrgs
	}

	var errs []error
	for _, orgID := range inUse {
		if _, ok := existing[orgID]; ok {
			continue
		}
		removed, err := c.cleanOrg(ctx, table, orgID)
		if removed > 0 {
			c.log.Info("Removed Orbit rows of a deleted organization", "table", table, "orgId", orgID, "rows", removed)
		}
		if err != nil {
			errs = append(errs, fmt.Errorf("organization %d: %w", orgID, err))
		}
	}
	return errors.Join(errs...)
}

// cleanOrg removes the rows of an organisation that is missing from Grafana's
// list, in batches. Before each batch Grafana must confirm that it is gone. The
// batch is read before that and deleted by row ID, so a row written later, for
// an organisation created again with the same ID, is never deleted.
func (c *orphanCleaner) cleanOrg(ctx context.Context, table string, orgID int64) (int64, error) {
	var removed int64
	for {
		ids, err := c.store.rowIDsOfOrg(ctx, table, orgID, cleanupBatchSize)
		if err != nil {
			return removed, fmt.Errorf("list the rows: %w", err)
		}
		if len(ids) == 0 {
			return removed, nil
		}
		gone, err := c.orgs.isGone(ctx, orgID)
		if err != nil {
			return removed, fmt.Errorf("check that it was deleted: %w", err)
		}
		if !gone {
			return removed, nil
		}
		n, err := c.store.deleteRows(ctx, table, ids)
		removed += n
		if err != nil {
			return removed, fmt.Errorf("delete %d rows: %w", len(ids), err)
		}
		if n == 0 {
			return removed, nil // Somebody else deleted them; the next run looks again.
		}
	}
}
