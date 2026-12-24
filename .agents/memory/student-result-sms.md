---
name: Student result SMS templates
description: Approved DLT templates vary by department and exam type for student-result messages.
---

Result SMS templates are approved separately by department and exam type (including unit tests, first term, and second term). Do not send one department's approved wording for another department or exam.

SCSSV 11th/12th SCIENCE uses its approved template 186181 (all exam types; ends `SSMSAG`). The variable before `SSMSAG` is filled with `Sainiki Vidyalay Sagroli`, as the user chose (handset delivery not yet confirmed).

SCSHS uses three approved SCSHS-only templates: `ALL EXAM RESULT` (168230) for standard 9-subject classes across all exams (PASS/FAIL; unused slots render as `NA`), `10th Class Exam Result` (128127, exact wording `Hindi/Sanskrtu-`) for 9th–10th Sanskrit / joint Hindi+Sanskrit / Purna Hindi classes on First Term, and `10th Class - Technical Exam Result` (128128, exact wording `Tech {#var#}` and `Thank you SCSHSS`) for 9th–10th V1/V3 vocational classes on First Term. Do not send incomplete/absent results or classes whose subjects (8th A/C Sanskrit with Art/WE/PE) cannot be mapped cleanly to an approved template.

SCSHS 8th A and 8th C First Term use approved template 200572 (one `Hindi/Sanskrit` line; 8th C sums Hindi 50 + Sanskrit 50), which replaces the earlier 8th A/C block. Handset delivery not yet confirmed.

**Why:** the user confirmed that each department and exam type has a distinct approved BulkSMSPlans template; changing the fixed text after approval may require reapproval.

**How to apply:** route by department plus exam type, preserve punctuation and spacing exactly, and verify provider DLR separately from the provider's accepted/completed status.
