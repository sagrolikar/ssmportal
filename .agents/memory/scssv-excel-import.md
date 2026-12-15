---
name: SCSSV Excel identity matching
description: Safe Aadhaar and roll-number matching rules for Sainiki school spreadsheet imports.
---

When an SCSSV spreadsheet repeats an Aadhaar, allow import only when every repeated row maps by a distinct roll to an existing roster student, and each student's saved Aadhaar is blank or matches the sheet. Do not use an ambiguous Aadhaar alone to choose an existing student. Reject repeated Aadhaar values that would create new records or conflict with a saved Aadhaar.

**Why:** Source sheets can already contain repeated Aadhaar values for different students, and older rosters may not yet have Aadhaar saved; rejecting the entire update prevents legitimate corrections. Aadhaar must still prevent duplicate new identities.

**How to apply:** Keep this exception SCSSV-only, validate all duplicate identities before persisting any roster change, and preserve the existing saved roll when Aadhaar matching identifies an existing student.

Keep all related student-upload behavior limited to the `SCSSV` department. Do not apply it to `SCSHS`, which also includes Sainiki hostel and high-school students.

**Why:** The user explicitly asked to leave the SCSHS hostel and high-school students untouched; this Excel change is only for SCSSV.

**How to apply:** Gate every related import/template behavior on the authenticated department being `SCSSV`; retain the existing path for SCSHS and all other departments.
