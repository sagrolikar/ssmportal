---
name: SANTHA/HR coexisting login systems
description: Multiple pre-existing login flows for SANTHA/HR tabs; reports of "password changed" are usually cache/path confusion, not code change.
---
The dashboard has several coexisting, pre-existing login systems for SANTHA/dept tabs:
- SANTHA-card dept login: `checkSanthaTabAccess` -> `authenticateSanthaTab`, hardcoded `santha`/`santha123`, ONE credential for all SANTHA dept tabs (tricolor modal). The HR dept tab button (`hr-dept-tab`) is wired to this.
- Admin per-tab credential system: `tabCredentials` object (e.g. `hr`/`hr123`, `library`/`lib123`), editable + viewable in admin.
- A password-only green "मानव संसाधन विभाग" modal ("सुरक्षित प्रवेश - SANTHA ...") using per-tab passwords like `hr123`.

**Why this matters:** Users may report "the password changed" or "live and preview show different logins." Before assuming a regression, verify with `git diff <last-Published-commit> HEAD -- templates/simple_org_dashboard.html` grepping for `santha123|hr123|checkSanthaTabAccess|authenticateSanthaTab|tabCredentials|password`. If empty, login is identical between live and dev — the difference is browser cache or the user looking at a different one of these coexisting login paths.

**How to apply:** Don't edit auth to "fix" a perceived difference that git shows doesn't exist; editing would create a real divergence from live. Publishing deploys the WHOLE current HEAD, not just recent commits.
