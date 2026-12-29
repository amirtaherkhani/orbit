// Code generated - EDITING IS FUTILE. DO NOT EDIT.

package v0alpha1

import (
	time "time"
)

// +k8s:openapi-gen=true
type AppLifecyclestatusOperatorState struct {
	// lastEvaluation is the ResourceVersion last evaluated
	LastEvaluation string `json:"lastEvaluation"`
	// state describes the state of the lastEvaluation.
	// It is limited to three possible states for machine evaluation.
	State AppLifecycleStatusOperatorStateState `json:"state"`
	// descriptiveState is an optional more descriptive state field which has no requirements on format
	DescriptiveState *string `json:"descriptiveState,omitempty"`
	// details contains any extra information that is operator-specific
	Details map[string]interface{} `json:"details,omitempty"`
}

// NewAppLifecyclestatusOperatorState creates a new AppLifecyclestatusOperatorState object.
func NewAppLifecyclestatusOperatorState() *AppLifecyclestatusOperatorState {
	return &AppLifecyclestatusOperatorState{}
}

// OpenAPIModelName returns the OpenAPI model name for AppLifecyclestatusOperatorState.
func (AppLifecyclestatusOperatorState) OpenAPIModelName() string {
	return "com.github.grafana.grafana.pkg.orbit.apis.orbit.v0alpha1.AppLifecyclestatusOperatorState"
}

// +k8s:openapi-gen=true
type AppLifecycleStatus struct {
	// Where the app stands, for example "review" or "setup". Not a closed list yet.
	State string `json:"state"`
	// The plugin version that an administrator last accepted.
	AcceptedVersion *string `json:"acceptedVersion,omitempty"`
	// When that version was accepted.
	AcceptedAt *time.Time `json:"acceptedAt,omitempty"`
	// operatorStates is a map of operator ID to operator state evaluations.
	// Any operator which consumes this kind SHOULD add its state evaluation information to this field.
	OperatorStates map[string]AppLifecyclestatusOperatorState `json:"operatorStates,omitempty"`
	// The version of the app's own database schema.
	SchemaVersion *string `json:"schemaVersion,omitempty"`
	// additionalFields is reserved for future use
	AdditionalFields map[string]interface{} `json:"additionalFields,omitempty"`
}

// NewAppLifecycleStatus creates a new AppLifecycleStatus object.
func NewAppLifecycleStatus() *AppLifecycleStatus {
	return &AppLifecycleStatus{}
}

// OpenAPIModelName returns the OpenAPI model name for AppLifecycleStatus.
func (AppLifecycleStatus) OpenAPIModelName() string {
	return "com.github.grafana.grafana.pkg.orbit.apis.orbit.v0alpha1.AppLifecycleStatus"
}

// +k8s:openapi-gen=true
type AppLifecycleStatusOperatorStateState string

const (
	AppLifecycleStatusOperatorStateStateSuccess    AppLifecycleStatusOperatorStateState = "success"
	AppLifecycleStatusOperatorStateStateInProgress AppLifecycleStatusOperatorStateState = "in_progress"
	AppLifecycleStatusOperatorStateStateFailed     AppLifecycleStatusOperatorStateState = "failed"
)

// OpenAPIModelName returns the OpenAPI model name for AppLifecycleStatusOperatorStateState.
func (AppLifecycleStatusOperatorStateState) OpenAPIModelName() string {
	return "com.github.grafana.grafana.pkg.orbit.apis.orbit.v0alpha1.AppLifecycleStatusOperatorStateState"
}
