---
name: SANTHA/HR coexisting login systems
description: Multiple pre-existing login flows for SANTHA/HR tabs; reports of "password changed" are usually cache/path confusion or an override, not a credential change.
---
The dashboard has had multiple coexisting, pre-existing login systems for SANTHA/dept tabs (do NOT store the actual passwords here — they live in code):
- Original GREEN per-department modal: `checkSanthaTabAccess` -> `showSanthaTabAuthModal` -> `verifySanthaTabAuth`, password-only per dept (plus a master override). This is what the LIVE site runs.
- A later ORANGE username+password modal: a second `checkSanthaTabAccess` -> `authenticateSanthaTab`, a single shared credential for all SANTHA dept tabs, and it insecurely revealed the password in an alert on wrong entry.
- An admin per-tab credential system (`tabCredentials`), editable + viewable in admin.

**Why this matters:** Two `checkSanthaTabAccess` declarations existed in the same script; JS uses the LAST declaration, so the orange one silently overrode the green one in dev. Live (older deployment) only had the green one. Result: dev/preview and live showed different login boxes even though "nothing changed" in recent commits — the divergence predated them.

**How to apply:**
- Before assuming a login regression, verify with `git diff <last-Published-commit> HEAD -- templates/simple_org_dashboard.html` grepping for the login function names. If empty, the difference is browser cache, a duplicate-definition override, or the user looking at a different coexisting login path — not a credential change.
- When two same-named functions exist, the later declaration wins; to restore the earlier behavior, rename/disable the later duplicate rather than editing many call sites.
- Publishing deploys the WHOLE current HEAD, not just recent commits, so an unpublished override will go live on the next publish.
