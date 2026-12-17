package orbit

import (
	"net/http"
	"time"

	"github.com/grafana/grafana/pkg/api/response"
	"github.com/grafana/grafana/pkg/api/routing"
	"github.com/grafana/grafana/pkg/middleware"
	contextmodel "github.com/grafana/grafana/pkg/services/contexthandler/model"
)

// InfoResponse is the body of GET /api/orbit.
type InfoResponse struct {
	APIVersion string         `json:"apiVersion"`
	Apps       []AppStatusDTO `json:"apps"`
}

// AppStatusDTO is one app's lifecycle state in the caller's organisation.
type AppStatusDTO struct {
	PluginID        string     `json:"pluginId"`
	Status          string     `json:"status"`
	AcceptedVersion *string    `json:"acceptedVersion,omitempty"`
	AcceptedAt      *time.Time `json:"acceptedAt,omitempty"`
	SchemaVersion   *string    `json:"schemaVersion,omitempty"`
	Updated         time.Time  `json:"updated"`
}

func (s *Service) registerAPIEndpoints(rr routing.RouteRegister) {
	rr.Get("/api/orbit", middleware.ReqSignedIn, routing.Wrap(s.getInfo))
}

// getInfo answers GET /api/orbit: the Orbit API version and the lifecycle state of
// the apps in the signed-in user's organisation (empty until the app registry, v0.4).
func (s *Service) getInfo(c *contextmodel.ReqContext) response.Response {
	rows, err := s.store.listAppLifecycles(c.Req.Context(), c.SignedInUser.GetOrgID())
	if err != nil {
		return response.Error(http.StatusInternalServerError, "Failed to read Orbit app lifecycle", err)
	}
	apps := make([]AppStatusDTO, 0, len(rows))
	for _, r := range rows {
		apps = append(apps, AppStatusDTO{
			PluginID:        r.PluginID,
			Status:          r.Status,
			AcceptedVersion: r.AcceptedVersion,
			AcceptedAt:      r.AcceptedAt,
			SchemaVersion:   r.SchemaVersion,
			Updated:         r.Updated,
		})
	}
	return response.JSON(http.StatusOK, InfoResponse{APIVersion: APIVersion, Apps: apps})
}
