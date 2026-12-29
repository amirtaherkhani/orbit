package kinds

config: {
	codegen: {
		goModule:     "github.com/grafana/grafana"
		goModGenPath: "pkg/orbit/apis"
		goGenPath:    "./apis"
		enableK8sPostProcessing: false
	}
	definitions: {
		genManifest: false
		genCRDs:     false
	}
	kinds: {
		grouping: "group"
	}
}
