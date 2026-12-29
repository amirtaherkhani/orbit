package kinds

manifest: {
	appName: "orbit"
	// The domain is not bought yet: renaming the group is free only until the
	// first release with this API (.orbit/docs/ARCHITECTURE.md section 12).
	groupOverride: "apps.orbit-lab.dev"
	versions: {
		"v0alpha1": v0alpha1
	}
	roles: {}
}

v0alpha1: {
	kinds: [applifecyclev0alpha1]
	// Off by default (OD38). Grafana's own setting switches it on:
	// [grafana-apiserver] runtime_config = apps.orbit-lab.dev/v0alpha1=true
	served: false
	codegen: ts: enabled: false
}
