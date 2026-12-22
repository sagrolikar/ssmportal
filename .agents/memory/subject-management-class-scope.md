---
name: Subject Management class scope
description: Preventing subjects from being saved under a class different from the teacher’s assigned report class.
---

For non-admin teachers, Subject Management must derive standard and division
from the assigned teacher class in both the form and the server endpoint. Treat
`HSC VOCATIONAL` and `HSC_VOCATIONAL` as the same `HSC_VOCATIONAL` division.

**Why:** A generic modal defaulted to division A. HSC Vocational subjects were
therefore saved under 12th A, disappeared from the HSC list after reload, and
then produced an “already exists” error when submitted again.

**How to apply:** Preselect and lock the assigned class in the UI for regular
teachers, but never rely on the UI alone; normalize and enforce the session’s
assigned class server-side. Keep master-admin cross-class configuration
available. For `HSC_VOCATIONAL` (where EM, ET, and MT trade teachers share the
same class name), scope Subject rows per `teacher_username` while keeping `''`
for all other classes; fall back to legacy `''` rows until a trade teacher adds
their own subjects, and block deleting shared legacy `''` rows from a trade
teacher session.