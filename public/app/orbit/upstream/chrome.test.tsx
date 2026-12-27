// Contract tests: they use Grafana's real modules and fail when the parts Orbit relies on change (ARCHITECTURE.md 14).
import { renderHook, act } from '@testing-library/react';
import { getGrafanaContextMock } from 'test/mocks/getGrafanaContextMock';
import { getWrapper } from 'test/test-utils';

import { AppChrome } from 'app/core/components/AppChrome/AppChrome';
import { getChromeHeaderLevelHeight } from 'app/core/components/AppChrome/TopBar/useChromeHeaderHeight';
import { KioskMode } from 'app/types/dashboard';

import { StockAppChrome, useChromeState, useKioskModeFromUrl, useStockHeaderHeight } from './chrome';

// A page on a route without chrome, such as the login page.
const chromelessRoute = { path: '/login', component: () => null, chromeless: true };

function setup(path = '/') {
  const context = getGrafanaContextMock();
  const wrapper = getWrapper({
    grafanaContext: context,
    renderWithRouter: true,
    historyOptions: { initialEntries: [path] },
  });
  return { chrome: context.chrome, wrapper };
}

describe('upstream/chrome', () => {
  it('gives the shell switch exactly Grafana’s own frame', () => {
    expect(StockAppChrome).toBe(AppChrome);
  });

  it('reads the frame state that pages set', () => {
    const { chrome, wrapper } = setup();
    const { result } = renderHook(() => useChromeState(), { wrapper });

    act(() => {
      chrome.setMatchedRoute(chromelessRoute);
      chrome.update({});
      chrome.setSidePanel({ full: 'full panel', compact: 'compact panel' });
    });

    expect(result.current.chromeless).toBe(true);
    expect(result.current.sidePanel?.full).toBe('full panel');
  });

  it('keeps Grafana’s header height: one level normally, none on chromeless pages', () => {
    const { chrome, wrapper } = setup();
    const { result } = renderHook(() => useStockHeaderHeight(), { wrapper });

    // Grafana starts chromeless until the first page updates the frame.
    act(() => chrome.update({}));
    expect(result.current).toBe(getChromeHeaderLevelHeight());

    act(() => {
      chrome.setMatchedRoute(chromelessRoute);
      chrome.update({});
    });
    expect(result.current).toBe(0);
  });

  // Grafana's image renderer turns ?kiosk into ?kiosk= (Grafana v13.4.1).
  it.each(['?kiosk', '?kiosk=', '?kiosk=1'])('turns kiosk mode on from the URL: %s', (search) => {
    const { chrome, wrapper } = setup(`/d/abc${search}`);
    renderHook(() => useKioskModeFromUrl(), { wrapper });
    expect(chrome.state.getValue().kioskMode).toBe(KioskMode.Full);
  });
});
