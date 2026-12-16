// Orbit's entry, reached from the SM01 seam in public/app/routes/RoutesWrapper.tsx (ARCHITECTURE.md 6, 8).
// It lands in the main bundle, so keep it small. It must not call Grafana's SM04 hooks while it loads.
import { ShellSwitch } from './shell/ShellSwitch';

/** The name RoutesWrapper renders. The kill switch inside picks Orbit's shell or Grafana's stock frame (OD1). */
export const AppChrome = ShellSwitch;
