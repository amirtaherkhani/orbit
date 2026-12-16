import { type PropsWithChildren, StrictMode } from 'react';
import { render, screen } from 'test/test-utils';

import { ShellSwitch } from './ShellSwitch';

jest.mock('../upstream/chrome', () => ({
  StockAppChrome: ({ children }: PropsWithChildren) => <div data-testid="stock-frame">{children}</div>,
}));
jest.mock('./AppShell', () => ({
  AppShell: ({ children }: PropsWithChildren) => <div data-testid="orbit-frame">{children}</div>,
}));

function renderAt(path: string) {
  return render(
    <StrictMode>
      <ShellSwitch>
        <div>Page</div>
      </ShellSwitch>
    </StrictMode>,
    { historyOptions: { initialEntries: [path] } }
  );
}

describe('ShellSwitch', () => {
  beforeEach(() => window.localStorage.clear());

  it('renders Grafana’s stock frame by default', () => {
    renderAt('/');
    expect(screen.getByTestId('stock-frame')).toHaveTextContent('Page');
    expect(screen.queryByTestId('orbit-frame')).not.toBeInTheDocument();
  });

  it('renders the Orbit shell when it is switched on', () => {
    renderAt('/?orbitShell=on');
    expect(screen.getByTestId('orbit-frame')).toHaveTextContent('Page');
    expect(screen.queryByTestId('stock-frame')).not.toBeInTheDocument();
  });

  it('renders the stock frame again when it is switched off', () => {
    window.localStorage.setItem('orbit-shell', 'on');
    renderAt('/?orbitShell=off');
    expect(screen.getByTestId('stock-frame')).toBeInTheDocument();
  });
});
