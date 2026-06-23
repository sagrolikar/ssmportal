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
- **How to apply:** keep additive; never touch other department tabs. When adding a section, replace its placeholder branch in `showSkillSection` and add the matching backend.
