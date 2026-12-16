import { store } from '@grafana/data';

import { readShellMode, SHELL_STORE_KEY } from './flags';

describe('readShellMode (kill switch, OD1 option A)', () => {
  beforeEach(() => {
    window.localStorage.clear();
    jest.restoreAllMocks();
  });

  it('uses the build-time default when nothing overrides it', () => {
    expect(readShellMode('')).toBe('stock');
    expect(readShellMode('', 'orbit')).toBe('orbit');
  });

  it('turns the shell on from the URL and remembers it for later page loads', () => {
    expect(readShellMode('?orbitShell=on')).toBe('orbit');
    expect(store.get(SHELL_STORE_KEY)).toBe('on');
    expect(readShellMode('')).toBe('orbit');
  });

  it('turns the shell off from the URL over a remembered on', () => {
    readShellMode('?orbitShell=on');
    expect(readShellMode('?orbitShell=off', 'orbit')).toBe('stock');
    expect(readShellMode('', 'orbit')).toBe('stock');
  });

  it('ignores unknown values in the URL and in storage', () => {
    expect(readShellMode('?orbitShell=maybe')).toBe('stock');
    expect(store.get(SHELL_STORE_KEY)).toBeUndefined();
    store.set(SHELL_STORE_KEY, 'yes');
    expect(readShellMode('', 'orbit')).toBe('orbit');
  });

  it('falls back to the stock frame when the switch cannot be read', () => {
    jest.spyOn(store, 'get').mockImplementation(() => {
      throw new Error('storage blocked');
    });
    expect(readShellMode('', 'orbit')).toBe('stock');
  });
});
