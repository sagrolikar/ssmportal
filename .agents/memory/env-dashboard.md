---
name: ENV (पर्यावरण व ग्रामीण विकास) dashboard
description: ENV uses its own standalone template (not the school dashboard); how its demand→purchase-committee flow is wired.
---

# ENV (पर्यावरण व ग्रामीण विकास) department

- ENV is NOT a school-style department. It renders its OWN standalone template `templates/env_dashboard.html` via route `/env-direct` (self-contained: own Bootstrap CDN, own `<script>`). It does NOT use `simple_org_dashboard.html`, so school features (stock, demand, HR) are absent unless added directly to this template.
- `/env-direct` is **direct-access with NO department-login gate**. Preserve that behavior without changing an existing department login.
  **Why:** ENV is entered directly from the institution project cards; requiring a school-style login breaks new demands.
  **How to apply:** shared demand submission must accept the ENV form's session-bound, ENV-only capability and validate the selected project against registered names. Never globally skip department authentication or trust a posted department code alone. Other departments retain their existing authorization.
- ENV stock records use the shared inventory tables under the fixed department code `ENV`; stock sub-departments are separate from `EnvProjectDept` names used by the demand form.
  **Why:** project/taluka names route purchase demands, while stock sub-departments classify inventory; combining them would mix two different lists.
  **How to apply:** ENV inventory APIs must pin reads/writes to `ENV`, use the shared `stock_items` and `sub_departments` storage so SANTHA's warehouse can see the records, and retain input/size limits because the dashboard is public.

## Demand → SANTHA खरेदी समिती (purchase committee)
- All department demands POST to `/api/submit-department-demand`; `demand_management()` shows SANTHA users ALL demands, so any submitted demand is visible to the committee regardless of department code.
- The submit route maps `dept_name`→code via a dict; unknown names fall back to session dept (None for ENV ⇒ would violate NOT-NULL). Special branches (`SANTHA_HOSTEL`, `HEALTH`, `ENV`) store a chosen name/code directly. ENV stores the **selected project department name** directly as `department` so the committee sees exactly which taluka project (मुखेड/नायगाव/बिलोली/कंधार/केदार/वडगाव) it is for.
- The demand form's department field is a `<select>` with a `+` button; names are persisted online in `EnvProjectDept` (`/api/env/project-depts` GET, `/api/env/add-project-dept` POST). The canonical default name "पर्यावरण व ग्रामीण विकास विभाग" is always present even with an empty table.
