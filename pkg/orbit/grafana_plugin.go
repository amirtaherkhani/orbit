package orbit

import (
	"context"

	"github.com/grafana/grafana/pkg/services/pluginsintegration/pluginstore"
)

// pluginReader is all that Orbit needs to know about Grafana's plugins. It is the
// one boundary to them: if a Grafana update changes pluginstore.Store, only
// grafanaPlugins changes.
type pluginReader interface {
	// version returns the version of a plugin that this server runs, and false when it
	// doesn't run the plugin.
	version(ctx context.Context, pluginID string) (string, bool)
}

type grafanaPlugins struct {
	store pluginstore.Store
}

func (g *grafanaPlugins) version(ctx context.Context, pluginID string) (string, bool) {
	p, ok := g.store.Plugin(ctx, pluginID)
	if !ok {
		return "", false
	}
	return p.Info.Version, true
}
