package kinds

import "time"

// AppLifecycle says where one app stands in one organisation. Its name is the
// plugin ID and its namespace is the organisation.
appLifecycleKind: {
	kind:       "AppLifecycle"
	pluralName: "AppLifecycles"
	scope:      "Namespaced"
	codegen: ts: enabled: false
}

applifecyclev0alpha1: appLifecycleKind & {
	schema: {
		// Nothing here is for the user to edit: Orbit moves an app forward, through
		// its own routes such as accept.
		spec: {}
		status: {
			// Where the app stands, for example "review" or "setup". Not a closed list yet.
			state: string
			// The plugin version that an administrator last accepted.
			acceptedVersion?: string
			// When that version was accepted.
			acceptedAt?: string & time.Time
			// The version of the app's own database schema.
			schemaVersion?: string
		}
	}
	routes: {
		"/accept": {
			"POST": {
				name: "createAccept"
				request: body: {
					// The plugin version that was reviewed. It must be the version Grafana runs now.
					version: string
				}
				response: {
					state:           string
					acceptedVersion: string
					acceptedAt:      string & time.Time
				}
				responseMetadata: typeMeta: false
			}
		}
	}
}
