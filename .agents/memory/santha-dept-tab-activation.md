---
name: SANTHA dept tab activation
description: Why SANTHA department tabs (HR etc.) can open blank and need the manual tab-recovery shortcut
---

# SANTHA department tab activation

All SANTHA department panes (`hr-dept`, `housing-dept`, `kitchen-dept`,
`construction-dept`, `vehicle-dept`, `kumar-store`, `warehouse`, `health-dept`,
`action-tracking`, plus `admin-info`) are **sibling `.tab-pane`s inside one
shared `.tab-content`** in `templates/simple_org_dashboard.html`. More than one
of them ships with `show active` by default (e.g. `admin-info`), so multiple
panes are visible/stacked at once.

`activateSanthaTab(tabType)` is the click-time activator. Its sibling-clear must
deactivate those siblings before adding `active show` to the target pane.

**Why:** It originally cleared `#santhaSubTabs .nav-link` /
`#santhaTabContent .tab-pane` — **IDs that do not exist in the DOM** — so the
clear was a no-op. The previously-active sibling pane stayed `active show` and
rendered on top, making the just-opened dept pane (HR was the reported case)
look blank / "inactive". Reloading or the tab-recovery path (`restoreTabState`)
fixed it because that path does a global `.tab-pane` clear + single-pane set.

**How to apply:** Clear siblings by walking the real parent
(`targetTabPane.parentElement` then `:scope > .tab-pane`) and clear the dept tab
buttons by their real class `.ultra-compact-tab`. Do NOT rely on
`#santhaSubTabs` / `#santhaTabContent`. The inner dept sub-tabs (e.g.
`employee-content` inside `hr-dept`, switched by `switchHRTab`) are nested
deeper, so `:scope > .tab-pane` leaves them untouched — keep it scoped to direct
children only.
