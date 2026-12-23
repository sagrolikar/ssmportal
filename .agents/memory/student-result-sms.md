---
name: Student result SMS templates
description: Approved DLT templates vary by department and exam type for student-result messages.
---

Result SMS templates are approved separately by department and exam type (including unit tests, first term, and second term). Do not send one department's approved wording for another department or exam.

SCSHS uses its approved `ALL EXAM RESULT` template (168230), which is exclusive to SCSHS and supports all exams (First Term, Second Term, Unit Test 1–4) and both PASS and FAIL results (`Result- {#var#}`). It has fixed subject labels for Marathi, Hindi, English, Math, Science, So.Sci., Art, WE, and PE (unused subjects render as `NA`), ending with `Thank you. Shri Chhatrapati Shivaji High School Sharadanagar Sagroli`. Do not send incomplete/absent results or classes whose subjects (such as Sanskrit-only or V1/V3 vocational) cannot be mapped cleanly to those labels.

**Why:** the user confirmed that each department and exam type has a distinct approved BulkSMSPlans template; changing the fixed text after approval may require reapproval.

**How to apply:** route by department plus exam type, preserve punctuation and spacing exactly, and verify provider DLR separately from the provider's accepted/completed status.
