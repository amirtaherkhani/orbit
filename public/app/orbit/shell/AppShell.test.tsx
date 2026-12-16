import { KBarProvider } from 'kbar';
import { StrictMode } from 'react';
import { getGrafanaContextMock } from 'test/mocks/getGrafanaContextMock';
import { act, render, screen, getWrapper } from 'test/test-utils';

import { AppShell } from './AppShell';

// The command palette loads lazily and draws nothing until it is opened; the rest of upstream/chrome stays real.
jest.mock('../upstream/chrome', () => ({
  ...jest.requireActual('../upstream/chrome'),
  CommandPalette: () => null,
}));

// A page on a route without chrome, such as the login page.
const chromelessRoute = { path: '/login', component: () => null, chromeless: true };

function setup(path = '/') {
  const context = getGrafanaContextMock();
  const wrapper = getWrapper({
    grafanaContext: context,
    renderWithRouter: true,
    historyOptions: { initialEntries: [path] },
  });
  const result = render(
    <StrictMode>
      <KBarProvider>
        <AppShell>
          <div>Page body</div>
        </AppShell>
      </KBarProvider>
    </StrictMode>,
    { wrapper }
  );
  // Grafana starts chromeless until the first page updates the frame, as Page does.
  act(() => context.chrome.update({}));
  return { ...result, chrome: context.chrome };
}

describe('AppShell (placeholder frame)', () => {
  it('draws the page anchors that drawers, dropdowns and the skip link rely on', () => {
    setup();
    const root = screen.getByTestId('orbit-shell');
    expect(root).toHaveClass('main-view');
    expect(root).toHaveAttribute('id', 'floating-boundary');

    const main = screen.getByRole('main');
    expect(main).toHaveAttribute('id', 'pageContent');
    expect(main).toHaveAttribute('tabindex', '-1');
    expect(main).toHaveTextContent('Page body');
  });

  it('moves focus to the page with the skip link', async () => {
    const { user } = setup();
    await user.click(screen.getByRole('link', { name: 'Skip to main content' }));
    expect(screen.getByRole('main')).toHaveFocus();
  });

  it('draws a header and the section side panel on framed pages', () => {
    const { chrome } = setup();
    expect(screen.getByTestId('orbit-shell-header')).toBeInTheDocument();

    act(() => chrome.setSidePanel({ full: <nav>Section menu</nav>, compact: null }));
    expect(screen.getByText('Section menu')).toBeInTheDocument();
  });

  it('draws only the page on chromeless pages, without re-mounting it', () => {
    const { chrome } = setup();
    const page = screen.getByText('Page body');

    act(() => {
      chrome.setMatchedRoute(chromelessRoute);
      chrome.update({});
    });

    expect(screen.queryByTestId('orbit-shell-header')).not.toBeInTheDocument();
    expect(screen.queryByRole('link', { name: 'Skip to main content' })).not.toBeInTheDocument();
    expect(screen.getByTestId('orbit-shell')).toHaveClass('main-view--chrome-hidden');
    expect(screen.getByText('Page body')).toBe(page);
  });

  it('hides the header in kiosk mode', () => {
    setup('/d/abc?kiosk');
    expect(screen.queryByTestId('orbit-shell-header')).not.toBeInTheDocument();
    expect(screen.getByRole('main')).toHaveTextContent('Page body');
  });
});
