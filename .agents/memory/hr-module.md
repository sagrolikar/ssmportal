---
name: HR module (मानव संसाधन)
description: How the HR/employee module's authorization and department isolation work, and why it follows the app's session model.
---

# HR module (मानव संसाधन)

HR tab exists in every department dashboard (3 sub-tabs: कर्मचारी प्रोफाईल / पगार व्यवस्थापन / हजेरी व्यवस्थापन). SANTHA is the admin master view (sees ALL depts, can delete, manage custom fields, paybill).

## Authorization model
- HR API authority is derived in `_hr_caller_context()`. It prefers the `X-HR-Dept` request header (the calling page's own department), falling back to `session['logged_in_department']` (or `user_department`, or authenticated `current_user.department`). Admin = dept in {SANTHA, MASTER_ADMIN, ADMIN} or `current_user.role == 'admin'`.
- **Why the header exists (cross-tab session bleed):** the Flask session cookie is single + shared across all browser tabs. Staff routinely keep many department dashboards open at once; opening one overwrites `session['logged_in_department']`, so the SANTHA central office tab would silently lose admin rights and its edits to already-submitted pay-bill rows would be skipped server-side (and paybill GET would 403). The frontend monkey-patches `window.fetch` (scoped strictly to `/api/hr/` URLs) to stamp every HR call with the page's `HR_DEPT`, making each page's authority deterministic regardless of which tab last touched the session. Consistent with the app's existing URL-param direct-access trust model.
- **Admin (SANTHA) can always edit submitted deductions AND attendance** and regenerate the corrected paybill. Submit only locks editing for the *department* (`if not is_admin and submitted: skip/403`); admin bypasses every submitted-lock. Paybill recomputes from live `EmployeeMonthlyDeduction`, so re-running after an admin edit reflects corrections.
- Non-admin callers are **forced to their own department** on list/create/export/attendance/paybill (client-supplied `department` is ignored). attendance-save re-validates each record's employee department server-side.
- Employee **delete** and **custom-field add/delete** are **admin-only** (return 403 otherwise). Photo upload restricted to jpg/jpeg/png/webp/gif.

## HR-tab login gate
- Per-department HR-tab login: username is always `hr`; password is per-dept (table `hr_dept_auth`, has a default); a global master password (hardcoded in app by explicit user requirement) always works. (Actual values live in code, not here — never copy credentials into memory.)
- Login = UX gate only: frontend `hrEnter()` shows a login card (calls `/api/hr/login`), sets a `sessionStorage` flag, then builds the module. It is **deliberately not** enforced on the HR data routes, matching the app's unauthenticated-dashboard model (same reasoning as below). SANTHA HR tab uses `checkSanthaTabAccess`, not this gate.
- Password change (`/api/hr/change-password`, surfaced as a card in each dept's प्रशासन tab) **must respect isolation**: non-admin callers can change only their OWN dept's password (403 on cross-dept); admin/SANTHA can change any. The master password or the dept's current password authorizes the change.

## Employee data is two-step (user-confirmed workflow)
- कर्मचारी प्रोफाईल (profile) tab add-form collects **personal info only** (name, dept, gender, dob, contact, email, address, photo, custom fields). It calls create.
- **New-employee validation rules (apply to every dept since the form is the shared `hrBuildModule` markup):** all personal fields compulsory EXCEPT photo (photo stays optional on purpose); contact exactly 10 digits; email format-checked; DOB must give age ≥ 18 as of today and cannot be future. Aadhaar (lives in the salary tab, not the create form) must be exactly 12 digits AND unique — uniqueness is enforced **server-side** in the update route (`Employee.aadhaar_number == X, id != self`), since the client can't see all depts' aadhaars; rejects with "हा आधार क्रमांक आधीच नोंदवला आहे". Aadhaar is validated only when non-empty (not forced required, so existing employees' salary saves don't break).
- **Retirement = DOB + 60 years, auto.** Computed by `hrRetireFromDob(dob)` using **pure YYYY-MM-DD string math** (year+60), NOT `new Date(...).toISOString()` — toISOString shifts the date back a day in IST/any +ve TZ. Create form fills a readonly Retirement field and sends it as `date_of_leaving`; salary tab auto-fills DOL from dob when `date_of_leaving` is empty. **Why string math:** architect caught the timezone off-by-one-day bug.
- नोकरी माहिती (Employment) + बँक व ओळख (Bank & Identity) + monthly gross salary are edited in the **पगार व्यवस्थापन (salary) tab** per-employee via an update endpoint (select employee → form populates from the loaded list → save). Create endpoint still tolerates/defaults those fields, so create never breaks if they are absent.
- **Why:** user explicitly chose the two-step split (don't merge back into one create form).

## Pay bill structure (PAY BILL REPORT format)
- Two kinds of money: (1) FIXED per-employee PAY structure set ONCE in the salary tab profile — Salary/HRA/CA/MA/EA + Employer EPF/Admin charges/Incentives; (2) DEDUCTIONS entered MONTHLY per emp+month by departments.
- Standard monthly deduction columns (image order): EPF, LIC, Micro LIC, Staff Advance, SAM Charges, SSM Mess, Calender, KKN Loan (=`nkn_loan`), General Donation, P.T. Plus admin-defined "event" deduction columns (e.g. बाबासाहेब निधी) stored as JSON `extra_deductions` keyed by `field_key`.
- Formulas (match the printed report): PAY Total = Salary+HRA+CA+MA+EA; Cost TOTAL = PAY Total + Employer EPF + Admin + Incentives; Total EPF (informational only) = emp EPF + Employer EPF + Admin; Deductions Total = sum(std + custom); **Net Payment = PAY Total − Deductions Total** (absence/attendance does NOT reduce net in this report).
- **Why:** user confirmed PAY + employer amounts are fixed monthly (set once), only deductions change; HRA here is a PAY allowance (part of PAY Total), distinct from any deduction column.
- Central report (`hrBuildPaybillReport`) is grouped-header (PAY | EMPLOYER | Total EPF | DEDUCTIONS | Deduction Total | NET | Signature), printed A4-landscape via `hrPrintPaybill` (new window). Header: "SANSKRITI SAMVARDHAN MANDAL, SHARADANAGAR-SAGROLI, DIST NANDED" + dept + "FOR THE MONTH OF".
- **Contract gotcha:** deduction-field DELETE is keyed by `field_key` (the chips only carry field_key/label, not numeric id). Keep delete-by-key — frontend chips and backend route must agree on the identifier.

## Paybill is accountant-only (SANTHA), departments only input
- Pay-bill GENERATION belongs to the central संस्था (SANTHA) accountant only; departments just enter input (attendance, deductions, salary/employment/bank). Enforced **server-side** (paybill route 403s non-admins) AND hidden in the UI (paybill section only rendered for isAdmin).
- **Why:** user: "विभाग फक्त input add करून submit करतात, मुख्य संस्था card मधील लेखापाल pay bill generate करतात." UI-hide alone is not enough — must 403 on the backend too (architect caught this).

## Attendance is a monthly per-employee calendar (not a per-date table)
- हजेरी (attendance) tab: pick employee + month → a calendar grid of that month renders. Click a day to toggle PRESENT (✓); leave empty = ABSENT. Save writes the WHOLE month: clicked days present, every other day absent.
- Calendar weekday headers use FULL Marathi day names (रविवार…शनिवार), Sunday-first to match JS Date.getDay(). User rejected the short abbreviations (सो/मं) as unclear.
- **Why:** user wanted to click each present date on a 1..N day calendar and leave absent days blank.
- **Gotcha:** saving marks ALL unclicked days (incl. future days of the current month, Sundays, holidays) as absent → paybill deducts per-day for them. Intended workflow is to fill the calendar at/after month end. Flag to user if over-deduction shows up.

## Department → central office paybill submission
- In the Monthly Deductions table, each employee row has a checkbox; department ticks the employees whose pay bill to send and clicks "केंद्रीय कार्यालयाकडे पाठवा". This records a submission per emp+month (dept-isolated) so the central office (SANTHA accountant) knows which inputs are ready. A status badge (पाठवले/प्रलंबित) shows per row.
- **Why:** division of labour — departments only enter input and SUBMIT; the central संस्था accountant generates the actual bill (see paybill accountant-only entry). Submission is just a "ready" flag, separate from saving the deduction values.
- The submit checkbox + send button + select-all are HIDDEN for SANTHA/admin (they have full edit access and are the receiver, not the sender); the status column is shown to everyone.
- **Submit = LOCK for departments:** once an emp+month is submitted, that employee's deduction inputs and attendance calendar become read-only for the department, and the deduction-save / attendance-save routes reject/skip it server-side. Admin (SANTHA) can always still edit. Enforced both client- and server-side (UI-disable alone is not enough).

**Why:** A code review flagged that HR trusted client-supplied dept/pk. Fixed isolation server-side. The reviewer also flagged that `/dashboard?dept=X` sets the session without authentication — but that is the **entire app's existing access model** (every route trusts session dept set by direct department access). HR deliberately follows the same model; hardening global direct-access auth is an app-wide concern, intentionally out of scope given the user's strict STABILITY / "don't touch existing behavior" rules.

**How to apply:** When adding HR endpoints, always go through `_hr_caller_context()`, force dept for non-admins, and gate cross-dept/admin actions on `is_admin`. Do not invent a new auth scheme — match the existing session model.

## SANTHA admin HR module is dynamically injected — gotchas
- The admin module HTML (the 3 inner pane-tabs कर्मचारी प्रोफाईल / पगार व्यवस्थापन / हजेरी व्यवस्थापन) is built at runtime via `hrBuildModule('hrRootAdmin','admin')` into a static `#hrRootAdmin` div inside the SANTHA `employee-content` pane.
- **Do NOT use Bootstrap `data-bs-toggle="pill"` for these injected inner tabs** — it's unreliable on dynamically-injected HTML and made the 3 sub-tabs intermittently inactive. Use explicit onclick `hrSwitchPane(paneId, btn)` (manual `.show/.active` toggle scoped via `:scope > .tab-pane`), matching the existing `switchHRTab` pattern.
- Build is made deterministic via `ensureHrAdminBuilt()` (retries if container/deps not ready) wired into the main `#hr-dept-tab`, plus a fallback build in `switchHRTab` when `employee-content` is shown with an empty `#hrRootAdmin`.
- **Why:** user saw the SANTHA HR sub-tabs as inactive and the module sometimes not rendering. The root cause was timing + Bootstrap data-API on injected DOM, not the backend.

## Sub-department (उपविभाग) in pay bill
- Each employee belongs to ONE sub-department, set ONCE in the पगार व्यवस्थापन (salary) profile. Stored on the employee profile (`Employee.sub_department` string), not per month.
- HR उपविभाग are COMPLETELY SEPARATE from stock. They live in their own `hr_sub_departments` table (model `HRSubDepartment`, unique(department_code, sub_department_name)), NOT stock's `sub_departments`. **Why:** user insisted "stock cha ani yacha kahi sambandh nahi" — pay-bill divisions are unrelated to warehouse divisions; HR add/delete must not touch stock and must not be blocked by stock items.
- The HR table starts EMPTY — there is NO seed from stock. (An earlier one-time copy-from-stock seed was removed and the 76 stock-derived rows were deleted, per user " te sarv kadhun taka".) Departments add their own pay-bill उपविभाग. **Do NOT re-introduce any stock→HR seed.**
- The pay bill report (`hrBuildPaybillReport`) shows a fixed `उपविभाग / Sub-Dept` column right after Name (header rowspan=2, body cell, TOTAL footer colspan=4). Backend `hr_paybill` must include `sub_department` per row for it to render. **Why:** user reported the saved उपविभाग wasn't appearing on the generated pay bill.
- HR-only routes (under `/api/hr/`, so the frontend fetch monkey-patch auto-stamps `X-HR-Dept`): GET `/api/hr/sub-departments/<dept>`, POST `/api/hr/add-sub-department`, DELETE `/api/hr/delete-sub-department/<id>`. All three enforce `_hr_caller_context()` (non-admin forced to own dept / 403). Delete has NO stock_items check and never deletes employee rows (employees keep their saved sub_department text).
- `/api/hr/deductions` and `/api/hr/paybill` accept an optional `?sub_department` filter, applied AFTER the non-admin dept-forcing so isolation is preserved. The deductions GET also returns the saved PAY fields per row so the deductions table shows Salary/HRA/CA/MA/EA/PAY as READ-ONLY columns (only deduction inputs stay editable).
- Frontend: both the deductions table and the central paybill have a उपविभाग filter; admin's filter repopulates when the main-dept filter changes (`hrPopulateDedSubFilter`/`hrPopulatePbSubFilter`). Deductions-table colspan must count 4 leading cols (Emp ID/नाव/विभाग/उपविभाग) + payCols + allCols + 2.
- User-facing label is "Deductions" (the Marathi "वजावट" was renamed to Deductions across the HR UI per user request; backend keys unchanged).
- **Sub-dept filter is correct — wrong results mean mis-tagged data:** `hr_deductions`/`hr_paybill` do exact `filter_by(sub_department=...)`. If a dept reports "selected X but see Y's staff", the employees are saved under the wrong उपविभाग, not a filter bug. Fix the tag in the salary tab. `hrLoadSubDeptOptions` has a per-`<select>` request token + `subdeptTouched` flag so a slow response can't clobber a newer load or the user's manual pick.
- **Send-to-central must save deductions first:** "केंद्रीय कार्यालयाकडे पाठवा" (`hrSubmitPaybills`) only created submission flags — entered deduction values were never persisted, so after submit everything showed 0 (and rows lock read-only). It now POSTs the current inputs to `/api/hr/deductions` before `/api/hr/paybill/submit`.
- **Two-tab edit→generate gap (admin):** the Monthly Deductions table (where Central HR edits values) lives in the हजेरी व्यवस्थापन pane, but "पगार बिल तयार करा" (`hrLoadPaybill`) lives in the पगार व्यवस्थापन pane and reads from saved DB. Editing without clicking "Deductions जतन करा" made the bill show stale values. Fix: `hrLoadPaybill` auto-saves the loaded deduction inputs (`hrCollectDedRecords`, admin-only, only when its month == paybill month) before generating, so admin edits always flow into the bill. Backend already lets admin edit submitted records and recomputes the bill live.

## Custom employee fields (department-scoped)
- HRCustomField now has a `department` column: NULL/''/'ALL' = GLOBAL (Central HR, shows for every dept); a dept code = private to that department. Existing rows stay NULL = global (backward compatible).
- GET /api/hr/custom-fields returns global + caller-dept fields only (each with `is_global`), so one dept never sees another dept's private fields — keeps isolation. POST: admin → global, dept → own dept. DELETE: dept can only delete its own (never a global field).
- Values live in `Employee.extra_data` (JSON keyed by field_key). Excel exports include custom columns: full-export = every field; employees export filtered to one dept = global + that dept's fields.
- Frontend: page is per-dept (SANTHA=admin vs dept), so the dept "Add extra field" box reuses the SAME element IDs (hrCustomFieldBox/hrNewFieldLabel/hrCustomFieldList) as the admin box — only one is ever in the DOM, so the shared hrAddCustomField/hrDeleteCustomField/hrRenderCustomFieldList work unchanged.

## HR Excel report headings
- All HR Excel exports go through `_hr_xlsx_heading(ws,title,subtitle,ncols)` + `_hr_xlsx_header_row(ws,headers)`: org name, report title, dept/sub-dept or month subtitle, generated-on, then a shaded bold column-header row. Deduction report keeps its trailing एकूण/TOTAL summary row.

## Hiding standard deduction columns (central office)
- Central HR can remove ANY deduction column, not just custom ones. Standard keys (`HR_STD_DEDUCTION_KEYS`) are HIDDEN (model `HRHiddenDeductionCol`, global), never deleted; custom fields are still deleted. `DELETE /api/hr/deduction-fields/<key>` hides if std else deletes custom; `POST /api/hr/deduction-fields/restore` un-hides. Both admin-only.
- `hr_get_deductions` + `hr_paybill` return `hidden_std`; `hr_paybill` excludes hidden keys from `ded_keys`/totals; frontend filters `HR_DED_COLS` by it in both the entry table and `hrBuildPaybillReport` (keep all three in lockstep or you get empty columns / mismatched totals).
- **Critical:** `hr_save_deductions` must only update std keys PRESENT in the request (`if k in rec`). Hidden columns aren't sent by the UI; defaulting missing keys to 0 silently wipes the stored value behind a hidden column. **Why:** architect caught this exact data-loss regression.

## Employee ID (emp_id) scheme
- `_hr_next_emp_id(department)` generates IDs prefixed with the DEPARTMENT code, e.g. `SCSHS-001`, `KVK-001`. The counter is keyed on the exact prefix namespace (`emp_id LIKE 'PREFIX-%'`); the hyphen delimiter stops a short prefix matching a longer one, so ids are unique by construction. Create flow retries on IntegrityError for concurrent-create safety. **Why:** user needs IDs that carry the dept code and never collide across departments when the whole org is exported together (and so are searchable). Old global `EMP###` scheme was replaced.
- emp_id is the string foreign key used by `hr_employee_attendance`, `hr_monthly_deductions`, `hr_paybill_submissions`. The DELETE employee route does NOT cascade — deleting an employee leaves orphan rows in those tables. If a full purge is needed, delete from all four tables by emp_id (only with explicit user permission).

## Central HR approval workflow (new-employee gating)
- Employees carry `approval_status` (VARCHAR(20), default `'approved'`). Startup additive ALTER adds the column then backfills NULL→'approved' so all pre-existing employees stay visible/usable.
- Create route: admin-created employees are `'approved'` immediately; department-created employees are `'pending'` ("प्रोसेसिंग" badge). Only Central HR (SANTHA) approves via अप्रुव्हल tab → flips to `'approved'` ("मंजूर").
- **Approved-only gating** is applied on every downstream flow that must not see un-approved staff: salary-employee dropdown, attendance GET + attendance/month GET, deductions GET, paybill GET, and all report exports. Frontend dropdowns also filter `approval_status==='approved'` (and the dept sub-filter must chain off the already-approved list, not re-read HR_ROWS).
- **Why:** user wants a department→central approval gate so new hires don't silently enter salary/attendance/paybill before the central office vets them. Default `'approved'` is deliberate so the feature is additive and never hides existing data.

## Central HR reports tab (रिपोर्ट, admin-only)
- Endpoints (all admin-gated via `_hr_caller_context`): `/api/hr/reports/deduction-types` (std `HR_DEDUCTION_LABELS` + custom `HRDeductionField` as `custom:<key>`), `/api/hr/reports/deduction-wise?deduction=&month=` (one deduction across ALL depts + bank/account/IFSC + TOTAL row, for a single consolidated cheque), `/api/hr/reports/full-export` (every approved employee + full salary structure). All-employees and dept-wise reuse `/api/hr/employees/export?department=`.
- Report downloads use `window.location` navigation (NOT fetch), so they bypass the `X-HR-Dept` fetch monkey-patch — they rely on the session fallback in `_hr_caller_context` (SANTHA session = admin). This is fine because the reports tab only exists in the admin module.

## Reusing the HR module in a SECOND on-page context (housing HR / VASTIGRUHA)
- The HR module reads its identity from page-global `HR_DEPT`/`HR_IS_ADMIN`. To host a SECOND HR context on the same page (the वसतीगृह HR sub-tab on the SANTHA dashboard, scoped to dept code `VASTIGRUHA`), the build/login/runtime call-sites read through `hrEffDept()`/`hrEffIsAdmin()`, which return `window.HR_DEPT_OVERRIDE` when set (else fall back to the page globals). Override defaults `null`, so every existing page (incl. SANTHA admin HR) behaves identically.
- **Only ONE HR module may live in the DOM at a time** — `#hrRootAdmin` and `#hrRootHousing` reuse the same child element IDs (hrEmpTableBody, hrCustomFieldBox, etc.). Entering housing HR sets override=`VASTIGRUHA`, clears `#hrRootAdmin`, then `hrEnter('hrRootHousing','dept')`; `ensureHrAdminBuilt()` resets override=null and clears `#hrRootHousing` before building admin. Leaving the housing HR sub-tab also drops the override.
- **The override is global mutable state + the fetch monkey-patch stamps `X-HR-Dept` from `hrEffDept()`**, so a lingering override would leak into unrelated `/api/hr/*` calls. Cross-context admin actions (e.g. `hrAdminChangePassword`) therefore pin `X-HR-Dept` + body dept to `window.HR_DEPT` explicitly instead of relying on the override being null.
- **Why:** VASTIGRUHA is a normal isolated dept (NOT in HR_ADMIN_DEPTS), so backend isolation already works via `_hr_caller_context()`; the only work was letting one page drive the module as a non-admin dept without disturbing the page's real admin identity. Additive-only, zero change to existing departments.

## Sub-tab (pill) switching — hrSwitchPane
- HR pills use `hrSwitchPane(paneId, btn)` (NOT Bootstrap data-API; unreliable on JS-injected HR HTML). It scopes the pane lookup to the clicked module root (`btn.closest('ul').parentElement`) with a global `getElementById` fallback, so the right pane switches even if pane IDs ever repeat across modules.
- **No duplicate pane IDs in practice:** `hrRoot` (line ~1109) renders only for `department.code != 'SANTHA'`; `hrRootAdmin` (~3697) only inside the `{% elif department.code == 'SANTHA' %}` block — they are mutually exclusive, so a page never has two HR modules. The scoping is defense-in-depth, not a live bug fix.
- **Debugging "Central HR tabs don't switch":** the whole HR module is built client-side by `hrBuildModule`, and `/dashboard` already sends `Cache-Control: no-cache`. So verify the *served* output, not just source: `curl -s "http://127.0.0.1:5000/dashboard?dept=SANTHA"` and grep for `hrSwitchPane` / pills / `hrRootAdmin` (should be 1) / `id="hrRoot"` (should be 0). If the served HTML is correct, a "tabs don't switch" report is almost always a stale client cache or an older deploy, not the code.
