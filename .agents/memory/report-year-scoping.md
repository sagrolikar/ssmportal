---
name: School Report academic-year scoping
description: How per-academic-year data isolation is enforced for the शिक्षण विभाग School Report System in organization_app.py
---

# School Report System — academic-year isolation

The 6 report tables (`student_data`, `ghatak_marks`, `first_term_marks`,
`second_term_marks`, `akarik_sankalit_marks`, `subjects`) each carry an
`academic_year VARCHAR(20)` column. All pre-existing rows were backfilled to
`'2025-26'` (LEGACY_REPORT_YEAR); the default new year is `'2026-27'`
(DEFAULT_REPORT_YEAR, deliberately empty for fresh entry). Each table's UNIQUE
constraint includes `academic_year` so a new year cannot collide with / overwrite
an older year.

## How scoping works (the key decision)
Instead of editing the ~100 scattered `.query` sites, there is ONE centralized
`do_orm_execute` event listener (`_apply_report_year_scope`) that adds
`with_loader_criteria(model, lambda cls: cls.academic_year == yr)` to EVERY ORM
SELECT/UPDATE/DELETE on those 6 models, where `yr = cur_report_year()`
(session-scoped, defaults to 2026-27).

**Why:** the codebase mixes years catastrophically if even one query site is
missed; a single choke point is auditable and guarantees no leak. Scoping
UPDATE/DELETE too means old-year data can never be edited or deleted from a
different year (matches the user's absolute no-data-loss rule) — including bulk
"clear all" / restore utilities, which now only affect the current year.

**How to apply / gotchas:**
- New ORM inserts auto-tag the year via model `default=cur_report_year`.
- Escape hatch for legitimate all-years work: `.execution_options(include_all_years=True)`.
- Raw SQL bypasses the ORM event — any new raw `text(... FROM <one of the 6 tables>)`
  or separate-engine query MUST add `AND academic_year = :ay` manually
  (existing ones: akarik subject fallback, SMS-sheet student query).
- `cur_report_year()` reads `session['report_year']`; set via `/school-reports/set-year`.
  A context processor (`inject_report_year`) exposes `report_year`/`report_years`
  to all templates for the dropdown.
- Migration + model columns + listener all live near the top/model section of
  organization_app.py and run idempotently at startup (dev now, prod on deploy).

## Dashboard stats are department-scoped too (not just year)
The `/school-reports` dashboard (`school_reports_dashboard`) computes REAL stats
(total students/classes/subjects/marks + per-class chart) via year-scoped ORM
queries, but also filters by department. **Decision:** `dept` defaults to
`'SCSHS'` when no department is in the session, so stats are NEVER aggregated
across all schools (which would leak cross-department counts). **Why:** without
the default, `_scope()` ran unfiltered and summed every school together. The
report system is SCSHS-primary, matching the `default='SCSHS'` on the models.

## Class-teacher changes and historical rosters

Historical rosters follow the currently assigned class teacher only when both
the live teacher assignment and the roster are unambiguous. Every roster
read/write must validate the active TeacherLogin username, department, and
class before using DB data or any legacy fallback; stale sessions fail closed.

**Why:** TeacherLogin is not year-scoped, while old StudentData rows retain the
previous teacher username. Matching only the row owner hides old class data
after reassignment; trusting a stale session or a single row without validating
the live assignment can expose that roster to the former or wrong teacher.

**How to apply:** Use the shared assignment/canonical-roster policy for list,
dashboard, Ahwal, detailed, upload, edit, and delete flows. Yearless temp files
are read-only 2025-26 fallbacks; all new backup writes include academic year,
and DB persistence failure must fail the operation rather than claim success.

## Read-only department reports after teacher reassignment

An administrative historical report may use a saved former-teacher roster only
when it uniquely covers all named assessed students of the selected exam.
Do not infer the roster from its size, newest ID, or roll numbers alone. This
evidence-based automatic exception does not apply to teacher-facing roster
access, edit, upload or delete. An explicitly user-confirmed historical snapshot
may be exposed to its currently assigned teacher as a read-only view (below).

**Why:** Historical reports can have several saved cohorts and no roster owned
by the currently assigned teacher. Blocking on current ownership hid intact
historical data even when the exam's student names identified the right cohort.

**How to apply:** Keep all stored rows and owners unchanged. If the evidence
is genuinely ambiguous, flag that class inline and label totals as partial,
rather than replacing the entire report with an error/dashboard screen.

## User-confirmed historical class view

For SCSHS 8A, 2025-26, the user selected the 53-student historical list. Keep it
separate from both the conflicting 44-student archive and the 2026-27 list of
55 students.

**Why:** The user explicitly chose the 53-student list after teacher reassignment
left two old sources and made the dashboard show zero. Current-year enrollment
does not determine which historical cohort is correct.

**How to apply:** Expose that confirmed source only for read-only roster views
and exports to the unambiguously assigned current class teacher. Keep owners,
source rows and marks unchanged; do not grant edit/upload/delete or rebind marks
by roll alone. Fail closed if the approved historical source cannot be uniquely
identified. Other departments, classes and academic years retain normal policy.
