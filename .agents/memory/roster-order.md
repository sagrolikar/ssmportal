---
name: Canonical marks and report roster
description: Student management, marks entry, reports, and print/PDF views share one display roster while preserving stored roll identity.
---

All education-department marks and report rosters must derive display name, surname-first order, and sequential display_roll from the same canonical roster as विद्यार्थी व्यवस्थापन. Only SCSHS सैनिकी students are grouped last. display_roll is presentation-only; stored roll_no, including leading zeros, remains the marks and edit identity. Edit requests should send the original stored roll so sorting cannot target another student.

**Why:** Sorting or using a visible row number as identity caused marks/report mismatches and could make editing the wrong student appear to create a duplicate.

**How to apply:** Reuse the canonical roster helper for new marks/report/PDF paths, keep stored roll in API payloads and links, and use a separate data attribute when a table visually shows display_roll. Report/PDF row count and TOTAL STUDENTS must equal the current permanent StudentData roster count—not only students with marks; missing marks display as not entered, not absent. Temp JSON and marks-derived subsets are legacy fallbacks only. Preserve the सैनिकी row/separator metadata whenever canonical rows are converted into API or template-specific dictionaries.

When a saved marks row's roll points to a different current student, redirect it only if its name uniquely identifies another student in the already scoped class roster. Keep exact-roll matching when there is no unique conflicting name match; never rewrite stored marks or roster data.

**Why:** Reused roll numbers can make saved marks disappear from the student's report or attach to the wrong student.

**How to apply:** Apply this read-only matching rule only after marks are scoped to the same department, class, and academic year. Ambiguous names must not be reassigned.

Source rosters can contain two different students with the same stored roll. A marks-entry “Saved” label must join by the resolved roster identity, never the raw roll alone. Preserve existing marks keys; new unit-test entries for duplicate source rolls need separate internal marks identities without rewriting the source roster.

**Why:** A duplicate source roll made the entry screen borrow another student's saved mark while the report correctly showed no separate record. A log showing a numeric mark does not prove which student owns it.

**How to apply:** Inspect the actual scoped roster and saved names/rolls before claiming recovery. Test entry rendering, save, reload and PDF counts together. Reject stale ambiguous saves before any writes. Never reconstruct missing student scores by copying the other student's record.

Department-wide totals must resolve roster ownership against the active class-teacher assignment before collapsing duplicate class records. Old and current teacher rosters can both remain active and have different sizes.

**Why:** An audit found internally consistent dashboard arithmetic built on superseded class rosters. Correct arithmetic does not prove the input roster is correct.

**How to apply:** Reconcile administrative reports against the roster shown to the current assigned teacher. Do not use whichever duplicate happens to be returned last; fail explicitly if multiple current owners have conflicting rosters. Missing marks are unknown/not entered, not evidence of absence.

When a report separates students with recorded marks, explicit absences, and no subject entry, show the arithmetic and define each group beside the KPI cards. Do not rely on small fine print.

**Why:** Users found a total confusing when recorded/attending students plus explicit absences did not equal enrollment because the no-entry group was shown separately.

**How to apply:** Explain that no-entry students are not automatically absent, and that adding this group to the other two reconciles to the roster total.

Education Council is an aggregate-only view. Reuse the department result
print's outcomes; do not create Council-specific pass rules or derive cutoffs
from annual Subject.max_marks. Annual/practical subject lists alone do not
establish the unit-test syllabus. Keep legacy combined assessments combined
unless separate marks exist.

In SCSHS school unit-test imports, `SOCIOLOGY` can mean History (confirmed for
6th A, 2026-27); college Sociology remains a genuinely different subject.

**Why:** The school report excluded those saved History marks as a college-only
subject. Production also contains real college Sociology, so globally renaming
the stored subject would corrupt its meaning.

**How to apply:** Keep this a school/unit-test report alias only, reuse it for
subject tables, totals and ranks, and never rename stored marks to fix display.

For student profiles opened from a department dashboard, use a dedicated
Student Information password gate; only that feature is gated, not other tabs.
The directory spans every department and defaults to all academic years, with an
explicit year filter. Each result and profile identifies its source year,
department, and any conflicting roster source.

**Why:** The direct department dashboard route itself does not establish an
authenticated identity, and profiles contain sensitive student identifiers.
The user explicitly chose institution-wide student search and then reported
missing students whose records existed only in the previous year. Unresolved
duplicate rosters must not silently hide matches.

**How to apply:** Keep the credential in Replit Secrets, bind authorization to
the dashboard session, and return only the selected student's allowlisted
profile fields after the gate succeeds. Only this read-only directory may
explicitly opt out of the automatic ORM year scope; group rosters by year as
well as department/class. Other school and marks screens remain year-isolated.
Mark multiple readable roster copies as conflicts instead of arbitrarily
choosing one. Search name words independently of their stored order; small
spelling suggestions must be visibly labelled, never treated as confirmed
student identity or used to rewrite names/marks.

Student Information profiles and their A4 preview/print must keep field headings
but leave values blank when teachers have not entered them (no missing-data
placeholder). Include the complete teacher profile and custom notes without
truncation; never print the surrounding dashboard.
**Why:** The user explicitly requested blank unfilled fields and complete A4
student dossiers without disturbing other departments.
**How to apply:** Keep styles/printing scoped to this feature; retain all text
across as many A4 pages as needed. Do not auto-fill unentered values, including
age from DOB; show only the teacher's saved information.

**Why:** The user clarified that Education Council only combines department
reports and must not define its own result rules. Separate report calculations
can make the same class show different outcomes.

**How to apply:** Reuse the existing department result calculation for each
class before aggregating department totals, including combining split term
subjects (such as गणित भाग १/२, विज्ञान भाग १/२, इतिहास/भूगोल, परिसर अ.१/अ.२,
Maths/Science I–II, and vocational लेखी/प्रात्यक्षिक parts) before scoring
pass/fail. Reconcile reports against their saved exam rows, including
explicitly unentered rows, and never split a combined mark into fabricated
component scores. Verify years separately, not against another year's preview
snapshot.

All student screens, edit forms, rank tables, reports, printouts and Excel
exports use the department's confirmed display order. Historical uploads
include different stored name orders; a universal last-word rotation is unsafe.

**Why:** The user explicitly corrected the required order to surname-first
everywhere. Rotating already surname-first historical source names put the
father first, affecting student lists as well as past-year results.

**How to apply:** Use the original source name and corroborating father-name
metadata to derive display order, without rewriting saved records or marks.
Opening/saving an unrelated edit and an unchanged Excel round-trip must preserve
the original stored name. Display ordering must not change stored roll identity.

For SCSSV teacher screens, keep the confirmed English display order
`Given Surname Middle` → `Surname Middle Given` (for example,
`Chandrakant Panchal Virendra` → `Panchal Virendra Chandrakant`). This is only
for presentation; keep every stored name and marks identity unchanged.

**Why:** The user confirmed this order for the Sainiki school's Student
Management, marks-entry and result tabs, while requiring other schools to remain
unchanged.

**How to apply:** Apply the SCSSV-only order at canonical roster display time so
all roster-backed tabs share it. Never save this reordered value into source
records or apply it to other departments.

IZEST rosters in 2026-27 have two stored orders: FeeDesk-synced classes (11th SCIENCE, 11th ART, 12th ART) store given/father/surname, while legacy shifted-Excel 12th A recovers names already in surname/given/father order. Display every IZEST class uniformly as surname/given/father.

**Why:** Applying a given/surname/father rotation to 11th SCIENCE put father names first (e.g. `Anil Yadlod Anushka` instead of `Yadlod Anushka Anil`), while rotating recovered 12th A names put father names first (e.g. `Abhijit Mahajan Shaurya` instead of `Mahajan Shaurya Abhijit`).

**How to apply:** Keep recovered shifted-Excel IZEST names unchanged (`_izest_recovered_name`) and apply `surname_first_student_name` to FeeDesk/standard IZEST rows. Keep this presentation-only; never rewrite stored student names.

Rank columns represent the top three distinct score levels: ties share a
rank, and the next score receives the next consecutive rank (1, 2, 2, 3).

**Why:** The user reported missing third-rank students when competition-style
ranking skipped a number after tied second-place students.

**How to apply:** Keep all tied students, their totals and percentages;
continue long lists on signed pages. Do not invent a third score level when
fewer than three distinct complete results exist.

For classes 1–8, first- and second-term report marks must come only from
AkarikSankalitMarks (आकारिक व संकलित). FirstTermMarks is the source for class 9
and above; never use it as a fallback for classes 1–8.

**Why:** The user explicitly said this source rule must not change; mixing
regular first-term marks into the Akarik report would misrepresent the assessment.

**How to apply:** If a class 1–8 report lacks marks, investigate the Akarik save
path, stored identities and report query. Do not bridge another marks table into
the report or create a class-specific display format.