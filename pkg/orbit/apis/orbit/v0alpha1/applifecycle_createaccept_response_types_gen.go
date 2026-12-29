// Code generated - EDITING IS FUTILE. DO NOT EDIT.

package v0alpha1

import (
	time "time"
)

// +k8s:openapi-gen=true
type CreateAcceptResponse struct {
	State           string    `json:"state"`
	AcceptedVersion string    `json:"acceptedVersion"`
	AcceptedAt      time.Time `json:"acceptedAt"`
}

// NewCreateAcceptResponse creates a new CreateAcceptResponse object.
func NewCreateAcceptResponse() *CreateAcceptResponse {
	return &CreateAcceptResponse{}
}

// OpenAPIModelName returns the OpenAPI model name for CreateAcceptResponse.
func (CreateAcceptResponse) OpenAPIModelName() string {
	return "com.github.grafana.grafana.pkg.orbit.apis.orbit.v0alpha1.CreateAcceptResponse"
}
