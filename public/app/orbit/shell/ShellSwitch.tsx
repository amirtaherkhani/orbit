import { type PropsWithChildren, useState } from 'react';

import { locationService } from '@grafana/runtime';

import { StockAppChrome } from '../upstream/chrome';
import { readShellMode } from '../upstream/flags';

import { AppShell } from './AppShell';

/** Renders the Orbit shell or Grafana's stock frame, as the kill switch says (OD1). Read once per page load. */
export function ShellSwitch({ children }: PropsWithChildren) {
  const [mode] = useState(() => readShellMode(locationService.getLocation().search));
  return mode === 'orbit' ? <AppShell>{children}</AppShell> : <StockAppChrome>{children}</StockAppChrome>;
}
