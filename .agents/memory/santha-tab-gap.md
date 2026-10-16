---
name: SANTHA dashboard white-gap between tabs and content
description: Why a big empty white box appears above tab content on the SANTHA dashboard, and the safe vs deeper fix
---

# SANTHA "big white gap" above tab content

Symptom: on the SANTHA dashboard, a large empty white box sits between the top
department tab strip and the actual tab content — reported as appearing on "all tabs".

## Root cause
- The SANTHA sub-tab switch function (`checkSanthaTabAccess`, the *effective* one at
  the lower/orange definition that overrides the earlier one) deactivates old panes via
  `document.querySelectorAll('#santhaTabContent .tab-pane')` and
  `#santhaSubTabs .nav-link`. **Those element IDs do not exist** in the template
  (they are only referenced in JS, never defined). So deactivation is a no-op.
- Consequence: the default-active `#admin-info` pane is never hidden when another tab
  is opened. It stays visible/stacked, and its inner boxes had `min-height: 80vh`,
  forcing ~80% viewport-height of empty white (worst when admin is logged in and the
  JS-populated tables fail to fill `#adminContent`).

## Safe fix applied
- Changed the three `min-height: 80vh` (on `#admin-info`, `#adminContent` container,
  `#adminDefaultContent`) to `min-height: auto`. Pure CSS, collapses the empty box,
  no tab logic / no data touched. Honors user rule "टॅबला धक्का लावू नका".

## Deeper fix (NOT done — needs explicit user OK)
- Make pane deactivation actually work, e.g. scope to the target pane's parent:
  `targetTabPane.parentElement.querySelectorAll(':scope > .tab-pane')`. This is the
  intent of the previously-rejected "change 2". Touches tab JS → only with permission.
- Two pre-existing console `SyntaxError`s ("Unexpected token '<' / '{'") come from
  literal `</script>` inside a `printWindow.document.write(\`...\`)` template literal
  in the QR-print code (needs `<\/script>` escaping = the rejected "change 1"). These
  break JS defined after that point and can leave JS-populated admin content empty.

**Why:** user is highly cost/stability sensitive and forbids touching tabs without
permission; prefer the bounded CSS fix first and confirm visibility before any JS edit.

## Stacked active panes (template-wide)
- #education main tab-pane is hard-coded "show active" in simple_org_dashboard.html, so at load it stacks below any dept's own default active pane. Global ssmDedupeActivePanes script (before </body>) keeps only first active direct child per .tab-content, on load + 1.5s interval. Don't add more statically-active main panes.

## Modals opened from a tab pane
- Move a modal to `document.body` immediately before calling `bootstrap.Modal.show()`.

**Why:** Dashboard tab-recovery scripts periodically rewrite pane visibility; a modal nested inside the pane can flash or close when those scripts run.

**How to apply:** Keep the modal markup where convenient, but detach it from its tab-pane at open time, then show it. Do not broaden tab selectors as a modal workaround.

## Central HR sidebar visible but content blank
- SANTHA's HR sub-tab switcher must target only direct children of `#hrTabContent`. A descendant selector also catches the nested Central HR sidebar panes and leaves them with inline `display:none`.
- The Central HR pane switcher must remove stale inline `display` styles before applying `show active`; Bootstrap classes cannot override inline `display:none`.

**Why:** the outer employee-management tab can be opened again after the Central HR module is built. Hiding every descendant pane then leaves the sidebar visible while the dashboard/content area is blank.

**How to apply:** outer tab switchers use `#hrTabContent > .tab-pane`; nested HR pane activation clears inline display on its direct pane siblings and target.
