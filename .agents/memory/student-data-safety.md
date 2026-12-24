---
name: Student data safety on roster writes
description: Standing owner rule - no roster action (edit, Excel, FeeDesk sync) may lose students or marks; Aadhaar is identity.
---

The owner requires: Aadhaar (from FeeDesk, not editable once filled) identifies a student, not roll number. FeeDesk sync, edits and uploads must never remove students with saved work, change an existing roll/name by sync, or detach marks.

**Why:** Renumbered rolls left thousands of marks on old numbers and teachers re-entered work.

**How to apply:** Any new roster write path must keep marks attached and never delete; capture a read-only before snapshot and compare after publish for data-affecting releases. Many students still lack Aadhaar,. HSC Vocational trades share roll numbers, so each trade teacher has a separate marks box; a replaced teacher login must keep access to that box.
