# Switch features on or off

For operators. These are Grafana's own switches, checked in Grafana v13.4.1. A change applies to the whole server, after a restart.

| Feature | Name | Default |
| --- | --- | --- |
| Page tabs of the Assistant | `grafana.assistantPageCanvas` | off |
| Assistant sidebar on the left or at the bottom | `grafana.extensionSidebarPlacements`, together with `grafana.extensionSidebarFloating` | off |
| Assistant sidebar floating over the page | `grafana.extensionSidebarFloating` | off |
| New admin side panel (experimental) | `grafana.navigationAdminSubNav` | off |
| Orbit's backend API (experimental) | `runtime_config` = `apps.orbit-lab.dev/v0alpha1=true` | off |
| Assistant button | plugin `grafana-assistantonboarding-app`, preinstalled by Grafana | shown |

The page tabs also need Grafana's own Assistant plugin: the switch alone shows nothing.

## Config file

```ini
[feature_toggles]
grafana.assistantPageCanvas = true

[grafana-apiserver]
runtime_config = apps.orbit-lab.dev/v0alpha1=true

[plugins]
# hides the Assistant button
disable_plugins = grafana-assistantonboarding-app
```

To switch a feature off again, set it to `false` or remove the line.

## Environment variables

One variable per feature:

```
GF_FEATURE_TOGGLES_grafana.assistantPageCanvas=true
```

Keep the dot and the exact letter case: `GF_FEATURE_TOGGLES_GRAFANA_ASSISTANTPAGECANVAS` does nothing. Many shells cannot `export` a name with a dot. There, use the config file or the list:

```
GF_FEATURE_TOGGLES_ENABLE=grafana.assistantPageCanvas,grafana.navigationAdminSubNav
```

The list is deprecated but still accepted; the server logs a warning. An entry for a single feature wins over the list.

To hide the Assistant button:

```
GF_PLUGINS_DISABLE_PLUGINS=grafana-assistantonboarding-app
```

To switch Orbit's backend API on:

```
GF_GRAFANA_APISERVER_RUNTIME_CONFIG=apps.orbit-lab.dev/v0alpha1=true
```

## Orbit's backend API

`runtime_config` is one comma-separated list for all of Grafana's APIs: add Orbit's entry to the entries you already have. Only Orbit's own name switches it on; `api/all=true` and `api/alpha=true` do not.

| Route, under `/apis/apps.orbit-lab.dev/v0alpha1` | Who | Answer |
| --- | --- | --- |
| `GET /namespaces/<namespace>/applifecycles` | Viewer and up | The organisation's apps and where each one stands |
| `GET /namespaces/<namespace>/applifecycles/<plugin-id>` | Viewer and up | One app |
| `POST /namespaces/<namespace>/applifecycles/<plugin-id>/accept`, body `{"version": "<reviewed version>"}` | Admin | Moves the app from `review` to `setup`. 409 when it is not in review, its plugin is not loaded, or Grafana runs another version |

- `<namespace>` is the organisation: `default` for organisation 1, `org-<id>` for the others. It must be the organisation the caller is signed in to, for a server administrator too.
- The data stays in Orbit's own table `orbit_app_lifecycle`. Do not add a `[unified_storage.applifecycles.apps.orbit-lab.dev]` section (OD38).
- It is `v0alpha1`: routes and fields may still change.
