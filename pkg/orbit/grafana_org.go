package orbit

import (
	"context"
	"errors"

	"github.com/grafana/grafana/pkg/services/org"
)

// orgReader is all that Orbit needs to know about Grafana's organisations. It is
// the one boundary to them: if a Grafana update changes org.Service, only
// grafanaOrgs changes.
type orgReader interface {
	// ids returns the IDs of all organisations.
	ids(ctx context.Context) (map[int64]struct{}, error)
	// isGone reports whether Grafana says that the organisation does not exist.
	// Any other failure is an error, never "gone".
	isGone(ctx context.Context, orgID int64) (bool, error)
}

type grafanaOrgs struct {
	service org.Service
}

func (g *grafanaOrgs) ids(ctx context.Context) (map[int64]struct{}, error) {
	orgs, err := g.service.Search(ctx, &org.SearchOrgsQuery{})
	if err != nil {
		return nil, err
	}
	ids := make(map[int64]struct{}, len(orgs))
	for _, o := range orgs {
		ids[o.ID] = struct{}{}
	}
	return ids, nil
}

func (g *grafanaOrgs) isGone(ctx context.Context, orgID int64) (bool, error) {
	_, err := g.service.GetByID(ctx, &org.GetOrgByIDQuery{ID: orgID})
	if errors.Is(err, org.ErrOrgNotFound) {
		return true, nil
	}
	return false, err
}
