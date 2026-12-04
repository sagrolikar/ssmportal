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
- Printed report titles and labels must also use the selected year; ORM query
  scoping does not correct a hardcoded year in the presentation template.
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
evidence-based administrative report fallback is separate from the class
teacher's normal class/year roster permissions (below).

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

**How to apply:** Bind the confirmed source by stable identity, never its current
student count: legitimate corrections/deletions can change the count. Do not
copy/reassign it or merge the competing cohorts. Fail closed if its identity
is ambiguous; do not rebind marks by roll alone.

## Normal correction rights survive teacher changes

The current assigned class teacher must be able to correct the selected year's
student list normally, like 5A. Teacher reassignment must not turn an old class
list into a read-only screen. Do not show “जुनी यादी — फक्त पाहण्यासाठी” or the
historical/read-only dashboard notice.

**Why:** The user explicitly rejected those restrictions and requested the same
Edit and correction behavior as other classes; class data belongs to its
department, class and academic year rather than the old teacher's username.

**How to apply:** Use the same authorized class/year source for the list,
dashboard, individual edits, bulk Excel corrections and uploads. Save into that
same source, retain its existing owner, reject stale former-teacher sessions,
and preserve other years, other class sources and saved marks.

## Legacy cross-school copies after reassignment

Some historical SCSHS class names contain both their real school roster and an
old copy of an SCSSV roster. Multiple sources do not automatically mean that
the class history is missing, and a new teacher username must not select a
different cohort.

**Why:** The 9A and 9B histories became invisible after teacher changes because
each also contained a different school's old import. Discarding stored rows,
choosing the newest/largest cohort, or attaching marks by roll alone would risk
other students' data.

**How to apply:** Keep every saved source and mark unchanged. Exclude a foreign
copy from source selection only with matching school-owner metadata,
file/class/year identity, and positive identity matches for every student.
For old profiles without school IDs, require the full student name, valid
birth date and parent name together, not names or roll numbers alone.
Unproven conflicting sources and unconfirmed multiple active class assignments must stay
blocked rather than expose a different teacher's/vocational stream's roster.
All class-facing reads and corrections must share this policy, including
assessment-entry APIs, which previously had a separate owner-only selector.

## Explicit current-teacher confirmation with duplicate active assignments

The user confirmed the current 9D class teacher while two class logins remained
active. That confirmation authorizes access to the identified historical class
source; it did not itself authorize disabling the other account. The user later
explicitly chose to retire the obsolete account and retain the existing 9F login.
This is permission to deactivate that confirmed obsolete login, not to delete
its archive, move students, merge accounts or change the retained login.

**Why:** Requiring a single active assignment globally would still hide the
confirmed teacher's history, while relaxing that guard globally could expose
other teachers' vocational-stream lists.

**How to apply:** Any exception must be limited to the confirmed login,
department, class, year and stable archive identity. Revalidate its live class
assignment on every read/write. Preserve other logins' existing behavior,
current-year sources, archive ownership and marks. Never silently switch to
another same-size archive if the selected source is missing.

Account retirement must retain the historical owner row and its identity.

**Why:** A retired teacher's saved source is still the current class teacher's
selected old-year roster; deleting or moving that archive would hide history
again even though the new login is correctly assigned.

**How to apply:** Limit any retirement to the verified obsolete account,
original assignment and confirmed replacement assignments. Disable sign-in
and stale-session access, but preserve all student/marks records and historical
source bindings. Do not infer retirement from a duplicate assignment alone.

Preview teacher assignments can lag production even when old account IDs match.

**Why:** The approved retirement's replacement-assignment checks matched live
records but correctly refused the preview database, which had older assignments.

**How to apply:** Verify live metadata using read-only production queries.
Never weaken identity/replacement guards or overwrite preview teacher assignments
just to make a data-repair check pass. Test the approved live conditions in
isolated fixtures and state when live application still requires publishing.
