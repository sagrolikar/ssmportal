---
name: Descriptive note persistence
description: Safe storage and scope for reusable Marathi descriptive sentences and student selections.
---

Descriptive sentence presets are shared by a department and academic year. Each selected student-subject note is stored separately within the department, year, and class, with a stable identity derived from roll number and normalized name so duplicate rolls do not collide. Empty submissions are non-destructive and must not delete prior notes.

**Why:** The user asked for reusable group-based sentences and explicitly said existing data must remain safe.

**How to apply:** Keep descriptive notes separate from marks and roster storage. Apply only non-empty updates, preserve literal saved sentences when presets change, and keep every read/write scoped to the teacher's department, year, class, and student identity.
