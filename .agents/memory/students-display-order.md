---
name: Students page display order vs stored order
description: Edit/Delete on the students page use display row numbers that must be mapped to stored JSON order
---
The teacher students page displays the class list sorted alphabetically by display name (marathi_name → english_name → 'विद्यार्थी {i}'), but StudentData.student_json_data keeps upload order.

**Rule:** any route that receives a row number from that page (edit/delete via loop.index) must map display index → storage index with the shared `_display_index_to_storage_index()` helper, whose sort key must EXACTLY mirror the page's display-name construction.

**Rule 2 (row picking):** a class can have MULTIPLE active StudentData rows (FeeDesk broadcasts to every matching teacher). Every consumer — list page, edit, delete, Excel download, get-students — must pick the record via the shared `_teacher_roster_record()` policy (prefer the logged-in teacher's own row, else max-id row), and edit/delete must save back to the SAME loaded record. **Why:** divergent `.first()` picks made the page display one row while edit loaded another → "Error: Student not found".

**Why:** after alphabetical sorting was added, index-based edit/delete silently hit the wrong student ("update hot nahi" complaint).

**How to apply:** if the page's sort or display-name fallback changes, change the helper in lockstep. Progress cards use positional roll_no lookup into the stored (unsorted) list — do not "fix" that to roll-field matching without checking existing links; rolls are not always contiguous.

Also: the edit modal's save button is `.btn-warning`, not `.btn-primary` — JS selectors that assume btn-primary silently null out. DOB on progress cards comes from the जन्मतारीख field (date_of_birth), not प्रवेश दिनांक (admission_date).

**Excel sheet name convention:** download writes Marathi/English name columns surname-first (already rotated — sort on the column directly, do NOT apply _surname_first again or the order double-rotates). Bulk upload rotates those two columns back via _first_name_first; a value equal to the stored name or its surname-first form is skipped so a plain download→upload round-trip never mutates names.

## Roster row selection (shared-class teachers)
- `_teacher_roster_record` + `_pick_roster`: prefer teacher's OWN StudentData row; fallback ONLY to rows with file_name prefix `feedesk_` (institution data). NEVER fall back to another teacher's Excel row — two teachers can share one class name (e.g. 12th HSC_VOCATIONAL EM/MT) and were seeing each other's uploads.
- **Why:** cross-teacher data disclosure; FeeDesk broadcasts a per-teacher row so own rows normally exist.
