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
available.