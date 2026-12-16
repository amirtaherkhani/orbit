import { css, cx } from '@emotion/css';
import { type PropsWithChildren, Suspense } from 'react';

import { type GrafanaTheme2 } from '@grafana/data';
import { Trans } from '@grafana/i18n';
import { floatingUtils, LinkButton, useStyles2 } from '@grafana/ui';

import { CommandPalette, useChromeState, useKioskModeFromUrl, useStockHeaderHeight } from '../upstream/chrome';

const MAIN_CONTENT_ID = 'pageContent';
// Same width as the stock frame. Where the section side panel goes in Orbit waits on DES-63.
const SIDE_PANEL_WIDTH = 240;

/**
 * Placeholder Orbit frame for the v0.1 spike (FEA-64). It draws the page anchors that Grafana's drawers, dropdowns and
 * skip link rely on, honours chromeless and kiosk pages, and keeps Grafana's header height until OD6 is decided. The
 * real top bar, dock and menu come in v0.2.
 */
export function AppShell({ children }: PropsWithChildren) {
  const state = useChromeState();
  const headerHeight = useStockHeaderHeight();
  const styles = useStyles2(getStyles, headerHeight);
  useKioskModeFromUrl();

  const showFrame = !state.chromeless;
  const showHeader = showFrame && headerHeight > 0;
  const sidePanel = showFrame ? state.sidePanel?.full : undefined;

  // chromeless is checked per part, not with an early return, so children are not re-mounted when it changes.
  return (
    <div
      id={floatingUtils.BOUNDARY_ELEMENT_ID}
      className={cx('main-view', { 'main-view--chrome-hidden': state.chromeless })}
      data-testid="orbit-shell"
    >
      {showFrame && (
        <LinkButton
          className={styles.skipLink}
          href={`#${MAIN_CONTENT_ID}`}
          onClick={(e) => {
            e.preventDefault();
            document.getElementById(MAIN_CONTENT_ID)?.focus();
          }}
        >
          <Trans i18nKey="app-chrome.skip-content-button">Skip to main content</Trans>
        </LinkButton>
      )}
      {showHeader && <header className={styles.header} data-testid="orbit-shell-header" />}
      <div className={styles.body}>
        {sidePanel && <div className={styles.sidePanel}>{sidePanel}</div>}
        <main className={styles.page} id={MAIN_CONTENT_ID} tabIndex={-1}>
          {children}
        </main>
      </div>
      {showFrame && (
        <Suspense fallback={null}>
          <CommandPalette />
        </Suspense>
      )}
    </div>
  );
}

const getStyles = (theme: GrafanaTheme2, headerHeight: number) => ({
  skipLink: css({
    position: 'fixed',
    top: -1000,
    ':focus': {
      left: theme.spacing(1),
      top: theme.spacing(1),
      zIndex: theme.zIndex.portal,
    },
  }),
  header: css({
    position: 'sticky',
    top: 0,
    zIndex: theme.zIndex.navbarFixed,
    height: headerHeight,
    background: theme.colors.background.primary,
    borderBottom: `1px solid ${theme.colors.border.weak}`,
  }),
  body: css({
    display: 'flex',
    flexGrow: 1,
    minHeight: 0,
  }),
  sidePanel: css({
    position: 'sticky',
    top: headerHeight,
    flex: `0 0 ${SIDE_PANEL_WIDTH}px`,
    height: `calc(100vh - ${headerHeight}px)`,
    overflowY: 'auto',
    borderRight: `1px solid ${theme.colors.border.weak}`,
  }),
  page: css({
    display: 'flex',
    flexDirection: 'column',
    flexGrow: 1,
    minWidth: 0,
    ':focus': { outline: 'none' },
  }),
});
