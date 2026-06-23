---
name: SCSHS Skill Development module
description: The कौशल्य विकास (Skill Development) tab is being built in phases; how its dashboard + menu are wired.
---

# SCSHS Skill Development (कौशल्य विकास) module

- Lives ONLY in SCSHS, inside `templates/simple_org_dashboard.html` as the `#skills-development` tab pane (wrapped in `{% if department.code == 'SCSHS' %}`). Entry is password-gated (see `verifySkillsAuthentication` in the template for the accepted passwords) via `authenticateSkillsDevelopment` → `forceSkillsTabActivation`, which manually toggles the pane's `active show` classes (not Bootstrap data-bs-toggle).
- Being built in **phases** at the user's request. **Phase 1 = Dashboard + left-side menu only**; the 9 menu groups (Student/Course/Teacher/Exam/Competition/Communication/Reports/Media/Indent) are placeholders that call `showSkillSection(id,label)` and show a "पुढील टप्प्यात" panel. Future phases fill each section.
- Dashboard data comes from `GET /api/skill-development/dashboard` in organization_app.py. **Phase 1 returns honest zeros/empty arrays** (no skill tables exist yet) with real month labels. As data-entry sections get built, extend this endpoint to query the new tables — do NOT fake numbers.
- Charts use **Chart.js** (CDN added once near the xlsx `<script>`; it was the project's first charting lib — before this the dashboards used only Bootstrap progress bars). `loadSkillDashboard()`/`renderSkillCharts()` populate KPIs + bar (skill-wise) + line (monthly trend), destroying old Chart instances before re-render.
- **How to apply:** keep additive; never touch other department tabs. When adding a section, replace its placeholder branch in `showSkillSection` and add the matching backend.
