import { store } from '@grafana/data';

// Kill switch, OD1 option A (ARCHITECTURE.md 9.4): a build-time default plus a local override per browser.
//
// - Build-time default: SHELL_BUILD_DEFAULT below. Change it and rebuild to switch every user. Off until v1 (OD11).
// - Local override: open any page with `?orbitShell=on` or `?orbitShell=off`. The choice is remembered in this browser
//   under SHELL_STORE_KEY and takes effect when the page loads.
// - Fail-safe: if the switch cannot be read, the stock Grafana frame renders.
//
// Option B, kept ready but not wired: read the legacy `[feature_toggles] orbitShell` key in this file, with one
// justified eslint-disable for @grafana/no-config-feature-toggles, and use it in place of SHELL_BUILD_DEFAULT. That gives
// operators a switch without a rebuild. Grafana may later read unknown legacy keys as undefined; the fail-safe then
// selects the stock frame.

export type ShellMode = 'orbit' | 'stock';

export const SHELL_BUILD_DEFAULT: ShellMode = 'stock';
export const SHELL_QUERY_PARAM = 'orbitShell';
export const SHELL_STORE_KEY = 'orbit-shell';

const OVERRIDES: Record<string, ShellMode> = { on: 'orbit', off: 'stock' };

function parseOverride(value: unknown): ShellMode | undefined {
  return typeof value === 'string' ? OVERRIDES[value] : undefined;
}

/** Which frame to render for a page load with this URL search string. */
export function readShellMode(search: string, buildDefault: ShellMode = SHELL_BUILD_DEFAULT): ShellMode {
  try {
    const asked = new URLSearchParams(search).get(SHELL_QUERY_PARAM);
    const fromUrl = parseOverride(asked);
    if (fromUrl && asked) {
      store.set(SHELL_STORE_KEY, asked);
      return fromUrl;
    }
    return parseOverride(store.get(SHELL_STORE_KEY)) ?? buildDefault;
  } catch {
    return 'stock';
  }
}
