class Component extends DCLogic {
// LifecycleActionButton (R10, R12): the button of a lifecycle step, in the colour of its action type (lifecycle_kit.py ACT:
// init, review, setup, migrate, enable, fail). Props: status (the step it acts on), or action, label and href; disabled; onClick.
// A step with a view of its own is a link to that board; the others are buttons. With onClick a link runs in place (the prototype).
// It decides the step, the label and the colour; C27 · Button draws it (lc_button.py).
renderVals() {
const p = this.props;
const BY = { notinit: ['init', 'Initialize', ''], review: ['review', 'Review', 'AddAppFlow.dc.html'], setup: ['setup', 'Setup', 'AppSetup.dc.html'],
setupwip: ['setup', 'Continue setup', 'AppSetup.dc.html'], migrate: ['migrate', 'Run migration', ''], ready: ['enable', 'Enable', ''], failed: ['fail', 'View details', ''] };
const d = BY[p.status] || BY.notinit; const href = p.href === undefined ? d[2] : p.href;
return { href: href || '', label: p.label || d[1], action: p.action || d[0], off: p.disabled === true || p.disabled === 'true', click: p.onClick };
}
}
