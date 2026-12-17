---
name: Descriptive note persistence
description: Safe storage and scope for reusable Marathi descriptive sentences and student selections.
---

Subject sentence banks are scoped by department, academic year, and subject, with no fixed sentence-count limit. Each student-subject entry is separate within the department, year, and class, with a stable identity derived from roll number and normalized name so duplicate rolls do not collide. A student may select 1–6 sentences for each subject.

**Why:** The user asked for independent subject choices and explicitly said existing data must remain safe.

**How to apply:** Keep descriptive notes separate from marks and roster storage. Save each subject selection independently, apply only non-empty updates, preserve literal saved sentences when presets change, and keep every read/write scoped to the teacher's department, year, class, and student identity.

Existing production tables are not altered by `db.create_all()`. Extend this feature only through additive schema migrations that preserve existing notes. Keep the old single-sentence column as a compatibility fallback while storing new multi-sentence choices separately; legacy rows without student identity must remain readable without guessing when duplicate rolls make them ambiguous.

**Why:** The deployed PostgreSQL table predated the `student_key` model field, causing note reads to fail despite the updated Python model.

**How to apply:** Before adding a model field used by an API query, migrate the existing table at startup and test the migration against a legacy-shaped table.

Term-specific selections live separately from the legacy student-subject table because its unique key has no term dimension. Legacy entries should remain visible as first-term notes unless a newer first-term entry replaces that student-subject pair.

**Why:** First and second term notes must coexist without rebuilding or weakening the deployed legacy table's uniqueness rules.

**How to apply:** Keep new term-based storage additive and preserve old records; only attach legacy rows to a roster student when the roll number is unambiguous.

The descriptive-notes home page keeps the student roster plus sentence-settings and PDF actions. Selecting a student's name opens an entry-only page with subject and sentence choices, one subject per student; saving returns a student-count message. PDFs preserve the subjects' saved selection order and separate them visually.

**Why:** The user wants teachers to complete one student's notes at a time and return to the roster before opening another student.

**How to apply:** Keep shared settings/PDF actions on the roster home page, and keep subject/sentence editing on the student's page. Save selected subject rows independently without waiting for other students; reject duplicate subjects and keep PDF order aligned with the saved selections.

The descriptive-notes demo route is only for a Replit development host. It uses generated demo identities/sentences and must never call the real save APIs; demo sentence settings stay in page memory.

**Why:** The user needs to review the multi-subject interface before publishing, while preview may not have a student roster and actual student data must stay private.

**How to apply:** Keep the development-host gate, visible fake-data warning, and non-persistent save behavior together if the demo preview changes.

Excel sentence imports use the provided one-sentence-per-row template, append to the existing subject bank, skip duplicates, and keep the saved bank unlimited. Saving an empty sentence list clears only that subject's reusable bank; prior student notes must remain untouched.

**Why:** The user requested unbounded bulk sentence import and removal of old presets that otherwise reappear.

**How to apply:** Keep upload validation and merging atomic; allow explicit empty-bank saves, but never delete student note records; preview/demo imports must only update in-memory demo state.

Gender agreement is a per-student presentation/save transformation, not a mutation of the shared sentence bank. Adapt supported Marathi, Hindi, and English forms only when the roster explicitly records female or male; leave unknown gender values unchanged.

**Why:** The same uploaded sentence bank is shared across classes, while sentence forms need to agree with each student's recorded gender.

**How to apply:** Preserve the original preset text and student identity. When adapting a selected sentence, display and save the student's gender-specific form without changing the shared bank. Keep gender transformations aligned in the entry UI and PDF output.

Save only the complete student-subject rows submitted by the teacher. Omitted students and subjects must remain unchanged, and a valid student's notes must not wait for the whole class to be complete.

**Why:** Teachers need to enter descriptive notes over time rather than complete every student's records in one sitting.

**How to apply:** Keep per-student save available, allow valid rows to save when other rows are incomplete, and never delete existing notes omitted from an update.

The printable two-term notes page uses the department/class profile for the school and staff names, and adjusts note font size to keep ordinary full selections on one A4 page. It embeds a static instance of the bundled Devanagari variable font for correct PDF shaping.

**Why:** Profile names must remain class-specific, and the variable font rendered incorrectly in the PDF engine until instantiated.

**How to apply:** Keep the class/department profile lookup scoped, preserve both terms side by side, and test both sparse and dense note sets for one-page A4 output.
