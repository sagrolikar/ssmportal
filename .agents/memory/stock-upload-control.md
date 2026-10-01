---
name: SANTHA Stock Upload master control
description: Policy and the durable reason a global JS poll (not tab events) drives the upload control
---

# SANTHA Stock Upload master control

A single master ON/OFF in the SANTHA warehouse controls whether ALL school
departments may upload stock, stored as one `department='ALL'` row.

## Policy: fail-closed, default OFF
Upload is INACTIVE by default and only active when SANTHA explicitly turns it ON.
Both backend default and every frontend check must be fail-closed: enable only
when `upload_enabled === true`; never `!== false` (that defaults to ON).
**Why:** the user explicitly required upload locked off until SANTHA opens it.

## Durable lesson: poll, don't rely on tab events
The SANTHA warehouse tab is password-gated, so Bootstrap's native tab `shown`
events never fire — MutationObserver, tab-activation hooks, and DOMContentLoaded
click listeners all failed (spinner stayed stuck). The reliable pattern is a
single always-running controller with two intervals: one re-fetches saved status,
one enforces UI. Any per-department UI gated on the warehouse tab being "opened"
must poll, not depend on tab events.

## Known caveat
There is no real role-based auth on these dashboards (routes build a throwaway
TempUser); the upload-setting write endpoint is policy-by-frontend only. Adding
true server-side authz would be a larger architectural change — out of scope
unless the user asks.

## Godown (TG) feature
- Godown is a separate SANTHA main tab; a full TG transfer flags the existing row. A partial transfer reduces the source row and creates a separate Godown batch for only the transferred quantity. Department stock management shows only rows with `in_godown=0`; TG batches remain visible in the Godown tab.
- **Why:** showing transferred batches alongside the department balance made the same item name look duplicated and obscured the remaining quantity. The Godown tab is the view for transferred stock.
- **How to apply:** lock each source row and split quantity and total value in one transaction. Keep TG rows in storage for audit/return transfers, but exclude them from the department's available-stock list and report their transferred quantity in the summary.
- **How to apply:** new SANTHA tabs must be registered in BOTH duplicate checkSanthaTabAccess implementations (tabNames, tabMappings, both tabConfig maps, tabsToHide, logout list, exclusive-mode tabId map) — the LATER checkSanthaTabAccess definition is the live one.
