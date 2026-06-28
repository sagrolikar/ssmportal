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
