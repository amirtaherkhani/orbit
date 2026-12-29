include ../../apps/sdk.mk

# Orbit's kinds are part of Grafana's root Go module, so there is no go.mod to
# update here (Grafana's own apps run update-app-sdk too). The App SDK version is
# Grafana's, from apps/sdk.mk.
.PHONY: generate
generate: install-app-sdk ## Generate apis/ from the CUE files in kinds/
	@$(APP_SDK_BIN) generate --source=./kinds/
	@gofmt -w ./apis
