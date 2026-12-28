// Package cli holds Orbit's commands for the operator: "grafana cli orbit …".
//
// Grafana reaches it through one seam: SM16 lists Command in
// pkg/cmd/grafana-cli/commands/commands.go. Everything else is here.
package cli

import (
	"context"
	"errors"
	"fmt"
	"time"

	"github.com/urfave/cli/v2"

	"github.com/grafana/grafana/pkg/cmd/grafana-cli/logger"
	"github.com/grafana/grafana/pkg/cmd/grafana-cli/utils"
	"github.com/grafana/grafana/pkg/infra/db"
	"github.com/grafana/grafana/pkg/orbit/migrations"
	"github.com/grafana/grafana/pkg/setting"
)

// DBAction is a command that needs Grafana's settings and database.
type DBAction = func(commandLine utils.CommandLine, cfg *setting.Cfg, sqlStore db.DB) error

// Command returns "grafana cli orbit". withDB is Grafana's own wrapper for
// commands that use the database (runDbCommand).
func Command(withDB func(DBAction) func(*cli.Context) error) *cli.Command {
	return &cli.Command{
		Name:  "orbit",
		Usage: "Orbit commands",
		Subcommands: []*cli.Command{
			{
				Name:  "restore",
				Usage: "Puts back Orbit's tables from the copy made before the last Orbit upgrade. Without --yes it only shows what would change.",
				Description: "Stop every Grafana server that uses the database first. " +
					"Everything Orbit stored after the copy was made is lost. Grafana's own tables do not change.",
				Action: withDB(restoreCommand),
				Flags: []cli.Flag{
					&cli.BoolFlag{
						Name:  "yes",
						Usage: "Restore now",
					},
				},
			},
		},
	}
}

func restoreCommand(c utils.CommandLine, cfg *setting.Cfg, sqlStore db.DB) error {
	engine := sqlStore.GetEngine()
	info, err := migrations.ReadCopy(engine, cfg)
	if err != nil {
		return fmt.Errorf("nothing was restored: %w", err)
	}
	show(info)

	if !c.Bool("yes") {
		logger.Info("\nNothing was changed. To restore, stop every Grafana server that uses this database, then run:")
		logger.Infof("  %s --yes\n", migrations.RestoreCommand)
		return nil
	}
	if err := migrations.Restore(context.Background(), engine, cfg); err != nil {
		return err
	}
	after, err := migrations.ReadCopy(engine, cfg)
	if err != nil {
		return errors.Join(errors.New("the restore finished, but its result could not be read"), err)
	}
	logger.Info("\nRestored. Orbit's tables now hold:")
	for _, t := range after.Tables {
		logger.Infof("  %s: %s\n", t.Name, rows(t.RowsNow))
	}
	logger.Infof("Start the Orbit version you used before Orbit %s. A newer one upgrades the tables again.\n", info.OrbitVersion)
	return nil
}

func show(info *migrations.CopyInfo) {
	logger.Infof("Copy of Orbit's tables, made %s before the upgrade to Orbit %s:\n", info.Created.UTC().Format(time.RFC3339), info.OrbitVersion)
	for _, t := range info.Tables {
		switch {
		case t.RowsOld < 0:
			logger.Infof("  %s: %s now, not in the copy: the table is removed\n", t.Name, rows(t.RowsNow))
		case t.RowsNow < 0:
			logger.Infof("  %s: missing now, %s in the copy\n", t.Name, rows(t.RowsOld))
		default:
			logger.Infof("  %s: %s now, %s in the copy\n", t.Name, rows(t.RowsNow), rows(t.RowsOld))
		}
	}
	if info.Interrupted {
		logger.Info("An earlier restore did not finish. Orbit does not start until a restore has finished.")
	}
	logger.Info("A restore loses everything Orbit stored after the copy was made. Grafana's own tables do not change.")
}

func rows(n int64) string {
	if n == 1 {
		return "1 row"
	}
	return fmt.Sprintf("%d rows", n)
}
