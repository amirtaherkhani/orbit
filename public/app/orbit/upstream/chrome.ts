// L5 anti-corruption layer for Grafana's frame (ARCHITECTURE.md 9.1). The shell reads the frame state through these
// functions and never calls chrome.update(); pages do that.
import { lazy, useEffect } from 'react';

import { locationSearchToObject, locationService } from '@grafana/runtime';
import { AppChrome } from 'app/core/components/AppChrome/AppChrome';
import { type AppChromeState } from 'app/core/components/AppChrome/AppChromeService';
import {
  getChromeHeaderLevelHeight,
  useChromeHeaderLevels,
} from 'app/core/components/AppChrome/TopBar/useChromeHeaderHeight';
import { useGrafana } from 'app/core/context/GrafanaContext';

export type ChromeState = AppChromeState;

/** Grafana's own frame, rendered when the Orbit shell is off. */
export const StockAppChrome = AppChrome;

/** Grafana's command palette (Ctrl+K), loaded on first use as the stock frame does. */
export const CommandPalette = lazy(() =>
  import('app/features/commandPalette/CommandPalette').then((module) => ({ default: module.CommandPalette }))
);

/** The frame state that pages set with chrome.update(). */
export function useChromeState(): ChromeState {
  const { chrome } = useGrafana();
  return chrome.useState();
}

/**
 * Height of the header that sticky bars on dashboards and alerting sit under. This is Grafana's own height (one or two
 * levels of 40 or 48px), not Orbit's: Orbit's header height waits on OD6 (DES-63).
 */
export function useStockHeaderHeight(): number {
  return useChromeHeaderLevels() * getChromeHeaderLevelHeight();
}

/** Keeps kiosk mode in step with the `kiosk` query parameter, as the stock frame does. */
export function useKioskModeFromUrl() {
  const { chrome } = useGrafana();
  const { search } = locationService.getLocation();
  useEffect(() => {
    chrome.setKioskModeFromUrl(locationSearchToObject(search).kiosk);
  }, [chrome, search]);
}
