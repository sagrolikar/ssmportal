---
name: Canonical marks and report roster
description: Student management, marks entry, reports, and print/PDF views share one display roster while preserving stored roll identity.
---

All education-department marks and report rosters must derive display name, surname-first order, and sequential display_roll from the same canonical roster as विद्यार्थी व्यवस्थापन. Only SCSHS सैनिकी students are grouped last. display_roll is presentation-only; stored roll_no, including leading zeros, remains the marks and edit identity. Edit requests should send the original stored roll so sorting cannot target another student.

**Why:** Sorting or using a visible row number as identity caused marks/report mismatches and could make editing the wrong student appear to create a duplicate.

**How to apply:** Reuse the canonical roster helper for new marks/report/PDF paths, keep stored roll in API payloads and links, and use a separate data attribute when a table visually shows display_roll. Report/PDF row count and TOTAL STUDENTS must equal the current permanent StudentData roster count—not only students with marks; missing marks display as not entered/absent. Temp JSON and marks-derived subsets are legacy fallbacks only. Preserve the सैनिकी row/separator metadata whenever canonical rows are converted into API or template-specific dictionaries.