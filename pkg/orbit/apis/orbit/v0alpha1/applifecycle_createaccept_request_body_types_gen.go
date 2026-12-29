// Code generated - EDITING IS FUTILE. DO NOT EDIT.

package v0alpha1

type CreateAcceptRequestBody struct {
	// The plugin version that was reviewed. It must be the version Grafana runs now.
	Version string `json:"version"`
}

// NewCreateAcceptRequestBody creates a new CreateAcceptRequestBody object.
func NewCreateAcceptRequestBody() *CreateAcceptRequestBody {
	return &CreateAcceptRequestBody{}
}

// OpenAPIModelName returns the OpenAPI model name for CreateAcceptRequestBody.
func (CreateAcceptRequestBody) OpenAPIModelName() string {
	return "com.github.grafana.grafana.pkg.orbit.apis.orbit.v0alpha1.CreateAcceptRequestBody"
}
