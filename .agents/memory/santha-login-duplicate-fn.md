---
name: SANTHA login = duplicate checkSanthaTabAccess gotcha
description: Why the HR/SANTHA tab login sometimes shows the wrong (orange) box instead of the green live one
---

# SANTHA tab login: the green-vs-orange duplicate-function trap

`templates/simple_org_dashboard.html` historically had TWO `function checkSanthaTabAccess(...)`
definitions in the same inline script:
- ~line 32231 `checkSanthaTabAccess(tabName, event)` — the ORIGINAL green, password-only
  login. **This is what the LIVE site (ssmportal.net) uses and what the user wants.**
- ~line 40038 `checkSanthaTabAccess(tabType, event)` — a later duplicate that rendered a
  generic ORANGE username+password box.

Because JS uses the LAST definition with a given name, the orange one silently overrode the
green one for EVERY SANTHA dept tab (hr, construction, health, housing, kitchen, store,
tracking, vehicle, warehouse) — so it changed not just the HR login look but all tab auth.

**Fix (keep it this way):** rename the later/orange one to
`checkSanthaTabAccess_orange_disabled` (leave its body as inert dead code for reversibility).
Then only the green #32231 function is live. Confirm with
`grep -n "function checkSanthaTabAccess" templates/simple_org_dashboard.html`.

**Why this keeps coming back:** a checkpoint ROLLBACK can revert this rename. The user once
assumed "the login will come back from the live site automatically after rollback" — it does
NOT. A rollback only changes the dev codebase; the deployed/live site is separate. After any
rollback, re-verify the duplicate is still renamed.

## Companion bug: exclusive mode hides all tabs after green login
Activating the green `checkSanthaTabAccess` ALONE is not enough — its success path calls
`activateSanthaTabExclusiveMode(tabName)` which sets `parentLi.style.display='none'` on EVERY
other SANTHA dept tab (iZest-style "only one tab visible"). Result: after logging into any one
tab, all other tabs (incl. education) vanish / look "inactive". This is the real "tab issue"
that historically followed the green-login commit and triggered a rollback — it was reverted,
never fixed.

**Fix:** add an early `return;` at the top of `activateSanthaTabExclusiveMode` (keep body as
dead code). Auth flags + tab-switching are handled by the caller, so disabling the hiding keeps
green login working while all tabs stay visible (matches live). `restoreTabState` does NOT
re-hide SANTHA dept tabs (it only handles Hostel/iZest/Skills exclusive systems), so no reload
regression. Both this and the orange-duplicate rename must survive any future rollback together.
