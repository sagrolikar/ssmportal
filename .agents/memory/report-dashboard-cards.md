---
name: School report dashboard stat cards
description: Where the शिक्षण विभाग report dashboard top stat cards get their counts, and the cross-school isolation rules for them.
---

# School Report dashboard stat cards (school_reports_dashboard route)

The शिक्षण विभाग dashboard is a single-class teacher view. Top cards:
एकूण विद्यार्थी (kept), फी भरलेले विद्यार्थी, कौशल्य विद्यार्थी, वसतिगृहातील विद्यार्थी.

Data sources for the three non-student cards:
- **कौशल्य विद्यार्थी** = `SkillStudent` count, dept-scoped AND **class-scoped when a class-teacher is logged in** (split teacher_class "5th B" → student_class "5th" + division "B"). **Why:** otherwise every class saw the same fixed whole-school total (e.g. 116), which confused teachers since the एकूण विद्यार्थी card next to it IS class-scoped. The donut chart reuses stats.kaushlya_students so it inherits the same scope. The standalone /school-reports/kaushlya detail page stays whole-school on purpose (it's a reference list).
- **वसतिगृहातील विद्यार्थी** = length of `temp_uploads/hostel_students.json`. **Gate this behind `dept == 'SCSSV'`** — the hostel roster is SCSSV-only (its upload template/records carry no department field), so other schools must show 0 or it leaks SCSSV data onto their dashboards.
- **फी भरलेले विद्यार्थी** = `COUNT(DISTINCT student_id)` across `receipt` + `fee_payment` via **raw SQL** (`db.session.execute(text(...))`), because those belong to the fee-management model set (app.py/models.py), not organization_app's db — `Model.query` would raise "app not registered".

**Why:** The fee system (`student`/`receipt`/`fee_payment` tables) has NO department/school column — it is one institution-wide fee pool. So "एकूण फी भरलेले" is correctly an institution total, not a per-department metric, and cannot be department-scoped without a schema change. Hostel JSON is the opposite: school-specific data with no key, so it must be hard-gated to its owning school.

**How to apply:** When adding any cross-cutting count to a per-department dashboard, check whether the source store has a department key. If yes, filter by it. If it's school-specific with no key (like hostel JSON), gate by the owning dept. If it's a genuinely global store (fee pool), label/treat it as an institution total — do not fake a per-dept split.
