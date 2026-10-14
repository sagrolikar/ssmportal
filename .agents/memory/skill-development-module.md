---
name: SCSHS Skill Development module
description: The कौशल्य विकास (Skill Development) tab is being built in phases; how its dashboard + menu are wired.
---

# SCSHS Skill Development (कौशल्य विकास) module

- Lives ONLY in SCSHS, inside `templates/simple_org_dashboard.html` as the `#skills-development` tab pane (wrapped in `{% if department.code == 'SCSHS' %}`). Entry is password-gated (see `verifySkillsAuthentication` in the template for the accepted passwords) via `authenticateSkillsDevelopment` → `forceSkillsTabActivation`, which manually toggles the pane's `active show` classes (not Bootstrap data-bs-toggle).
- Being built in **phases** at the user's request. **Phase 1 = Dashboard + left-side menu only**; the 9 menu groups (Student/Course/Teacher/Exam/Competition/Communication/Reports/Media/Indent) are placeholders that call `showSkillSection(id,label)` and show a "पुढील टप्प्यात" panel. Future phases fill each section.
- Dashboard data comes from `GET /api/skill-development/dashboard` in organization_app.py. It now queries the real tables (student count, course count, summed fee_paid, skill-wise + monthly-trend) — keep it honest, never fake numbers; extend it as more sections get built.
- **Phase 2 built**: विद्यार्थी व्यवस्थापन (student registration) + प्रशिक्षक व्यवस्थापन (trainer profiles). Tables `skill_students`, `skill_trainers`, `skill_courses` (all carry `department`, hardcoded SCSHS via `SKILL_DEPT`). APIs under `/api/skill-development/{skills,students,students/template,students/upload,trainers}`. The skill dropdown is populated from `skill_courses`; the "+" button POSTs a new course. Excel template ships ONE example row prefixed "उदा." — the upload endpoint MUST skip rows whose name starts with "उदा." or equals the header "नाव" so the sample isn't imported.
- Charts use **Chart.js** (CDN added once near the xlsx `<script>`; it was the project's first charting lib — before this the dashboards used only Bootstrap progress bars). `loadSkillDashboard()`/`renderSkillCharts()` populate KPIs + bar (skill-wise) + line (monthly trend), destroying old Chart instances before re-render.
- **Phase 3 built**: the pane is split into two sub-tabs — कौशल्य व्यवस्थापन (existing mgmt UI, `#skillMgmtWrap`) and कौशल्य शिक्षक (`#skillTeacherWrap`: trainer login card → trainer dashboard). Trainer logins (username/password_hash/login_skill on `skill_trainers`, additive ALTER) are created from the mgmt side ("शिक्षक लॉगिन" menu item). Trainer session = `session['skill_trainer_id']` (independent of dept login); all `trainer/*` APIs filter by `department=SKILL_DEPT` AND the trainer's `login_skill`. Attendance (`skill_attendance`, P/A per date, upsert) + curriculum/task records (`skill_class_records`, record_type curriculum|task) + report roll-ups. Mgmt routes stay on `_skill_dev_authorized()` — same gate as the rest of the module (SCSHS dashboard is itself password-gated); architect flagged this as session-only auth, accepted deliberately for consistency.
- **How to apply:** keep additive; never touch other department tabs. When adding a section, replace its placeholder branch in `showSkillSection` and add the matching backend.
- Trainer view sub-tabs: डॅशबोर्ड (name/skill/dept + student/fee KPIs, fee "paid" = remaining blank-or-0 AND paid>0, comma-stripped parse) is landing tab; attendance tab defaults every student to Present so teacher only clicks absentees.
- Mgmt हजेरी व्यवस्थापन = per-skill present/absent/unmarked summary by date (attendance-summary API, mgmt-gated), wired to विद्यार्थी व्यवस्थापन → दैनिक उपस्थिती menu item.

## Multi-department (July 2026)
- Skill Development is now multi-dept: SKILL_DEPTS=('SCSHS','IZEST'); data scoped per row via department column through _skill_dept() (session context), NOT the old SKILL_DEPT constant.
- **Why:** iZest became an independent department with its own SCSHS-style dashboard (/izest-dashboard); its skill data must never mix with SCSHS.
- **How to apply:** adding another skill-dev dept = add code to SKILL_DEPTS + give its dashboard route session['logged_in_department']. Gate rule: even admins need an explicit skill-dept session context, else _skill_dept() would silently default to SCSHS and writes could land in the wrong dept.

## Package fee KPIs (Aug 2026)
- Per-skill fixed package price lives in SkillCourse.package_fee (edited via "कौशल्य कोर्सेस" section, /api/skill-development/package-fees GET/POST).
- Dashboard KPI hishob: per student, paid-toward-package = min(FeeDesk fee_paid, package price) — cap prevents नियमित fee from inflating package collection; skills without a price contribute 0.
- "सक्रिय विद्यार्थी" card was replaced by "एकूण प्रलंबित फी" (package_remaining); कोर्सेस KPI = max(SkillCourse count, distinct normalized student skills).

## Education monitoring year buckets (Oct 2026)
- For the council dashboard, bucket SkillStudent registrations by `created_at` (registration year) and SkillClassRecord activities by `record_date`; vocational batches use stored academic year, then start date, and legacy rows remain unassigned until mapped.
- **Why:** These legacy tables do not carry a reliable per-row academic year and some vocational rows lack a department; inferring or silently assigning a different year/department would misstate comparisons.
- **How to apply:** Keep the dashboard's source-date basis visible; map unmatched vocational batches to their verified department/year before treating their counts as scoped.
