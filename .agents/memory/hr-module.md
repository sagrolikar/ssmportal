---
name: HR module (मानव संसाधन)
description: How the HR/employee module's authorization and department isolation work, and why it follows the app's session model.
---

# HR module (मानव संसाधन)

HR tab exists in every department dashboard (3 sub-tabs: कर्मचारी प्रोफाईल / पगार व्यवस्थापन / हजेरी व्यवस्थापन). SANTHA is the admin master view (sees ALL depts, can delete, manage custom fields, paybill).

## Authorization model
- HR API authority is derived in `_hr_caller_context()` from `session['logged_in_department']` (or `user_department`, or authenticated `current_user.department`). Admin = dept in {SANTHA, MASTER_ADMIN, ADMIN} or `current_user.role == 'admin'`.
- Non-admin callers are **forced to their own department** on list/create/export/attendance/paybill (client-supplied `department` is ignored). attendance-save re-validates each record's employee department server-side.
- Employee **delete** and **custom-field add/delete** are **admin-only** (return 403 otherwise). Photo upload restricted to jpg/jpeg/png/webp/gif.

## HR-tab login gate
- Per-department HR-tab login: username is always `hr`; password is per-dept (table `hr_dept_auth`, default `123`); a global master password (`2554`, hardcoded by explicit user requirement) always works.
- Login = UX gate only: frontend `hrEnter()` shows a login card (calls `/api/hr/login`), sets a `sessionStorage` flag, then builds the module. It is **deliberately not** enforced on the HR data routes, matching the app's unauthenticated-dashboard model (same reasoning as below). SANTHA HR tab uses `checkSanthaTabAccess`, not this gate.
- Password change (`/api/hr/change-password`, surfaced as a card in each dept's प्रशासन tab) **must respect isolation**: non-admin callers can change only their OWN dept's password (403 on cross-dept); admin/SANTHA can change any. Master `2554` or the dept's current password authorizes the change.

**Why:** A code review flagged that HR trusted client-supplied dept/pk. Fixed isolation server-side. The reviewer also flagged that `/dashboard?dept=X` sets the session without authentication — but that is the **entire app's existing access model** (every route trusts session dept set by direct department access). HR deliberately follows the same model; hardening global direct-access auth is an app-wide concern, intentionally out of scope given the user's strict STABILITY / "don't touch existing behavior" rules.

**How to apply:** When adding HR endpoints, always go through `_hr_caller_context()`, force dept for non-admins, and gate cross-dept/admin actions on `is_admin`. Do not invent a new auth scheme — match the existing session model.
