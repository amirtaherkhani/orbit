# Switch features on or off

For operators. These are Grafana's own switches, checked in Grafana v13.4.0. A change applies to the whole server, after a restart.

| Feature | Name | Default |
| --- | --- | --- |
| Page tabs of the Assistant | `grafana.assistantPageCanvas` | off |
| Assistant sidebar on the left or at the bottom | `grafana.extensionSidebarPlacements`, together with `grafana.extensionSidebarFloating` | off |
| Assistant sidebar floating over the page | `grafana.extensionSidebarFloating` | off |
| New admin side panel (experimental) | `grafana.navigationAdminSubNav` | off |
| Assistant button | plugin `grafana-assistantonboarding-app`, preinstalled by Grafana | shown |

The page tabs also need Grafana's own Assistant plugin: the switch alone shows nothing.

## Config file

```ini
[feature_toggles]
grafana.assistantPageCanvas = true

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
