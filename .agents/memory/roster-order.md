---
name: Canonical marks and report roster
description: Student management, marks entry, reports, and print/PDF views share one display roster while preserving stored roll identity.
---

All education-department marks and report rosters must derive display name, surname-first order, and sequential display_roll from the same canonical roster as विद्यार्थी व्यवस्थापन. Only SCSHS सैनिकी students are grouped last. display_roll is presentation-only; stored roll_no, including leading zeros, remains the marks and edit identity. Edit requests should send the original stored roll so sorting cannot target another student.

**Why:** Sorting or using a visible row number as identity caused marks/report mismatches and could make editing the wrong student appear to create a duplicate.

**How to apply:** Reuse the canonical roster helper for new marks/report/PDF paths, keep stored roll in API payloads and links, and use a separate data attribute when a table visually shows display_roll. Report/PDF row count and TOTAL STUDENTS must equal the current permanent StudentData roster count—not only students with marks; missing marks display as not entered/absent. Temp JSON and marks-derived subsets are legacy fallbacks only. Preserve the सैनिकी row/separator metadata whenever canonical rows are converted into API or template-specific dictionaries.

Department-wide totals must resolve roster ownership against the active class-teacher assignment before collapsing duplicate class records. Old and current teacher rosters can both remain active and have different sizes.

**Why:** An audit found internally consistent dashboard arithmetic built on superseded class rosters. Correct arithmetic does not prove the input roster is correct.

**How to apply:** Reconcile administrative reports against the roster shown to the current assigned teacher. Do not use whichever duplicate happens to be returned last; fail explicitly if multiple current owners have conflicting rosters. Missing marks are unknown/not entered, not evidence of absence.

When a report separates students with recorded marks, explicit absences, and no subject entry, show the arithmetic and define each group beside the KPI cards. Do not rely on small fine print.

**Why:** Users found a total confusing when recorded/attending students plus explicit absences did not equal enrollment because the no-entry group was shown separately.

**How to apply:** Explain that no-entry students are not automatically absent, and that adding this group to the other two reconciles to the roster total.