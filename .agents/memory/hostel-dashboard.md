---
name: SANTHA hostel dashboard modules
description: वसतीगृह dashboard — generic CRUD registry, assign/capacity gotchas, meals upsert
---
- All hostel dashboard modules (rooms/assign/rectors/leaves/health/meals/complaints/notices) go through ONE generic endpoint /api/santha/hostel/<module> driven by _HOSTEL_CRUD registry (Model + field whitelist). Add new modules there, not new routes.
- **Gotcha:** the generic handler does db.session.add(r) BEFORE validation; any validation query triggers autoflush and inserts r prematurely. Wrap validation queries in `with db.session.no_autoflush:` (fresh each time — do NOT store the ctx manager) and use `db.session.flush([old])` to delete-before-insert around unique constraints.
- Room assignment: one room per student (uq_hostel_room_student), capacity enforced server-side, room delete cascades assigns manually (no FKs).
- Meals upsert by day+meal_type BEFORE creating a new row (dup-check-after-add was broken).
- Frontend: generic hostelModRender/Draw/Save/Delete driven by _hstModCfg in simple_org_dashboard.html; sidebar buttons are plain onclick (no data-bs-toggle).
- Student/fee data still comes ONLY from FeeDesk sync `hostel_students` payload key — FeeDesk repl must send it or lists stay empty.
- SANTHA hostel dashboard shows ONLY 4 groups: सरदार/समर्थ/अनुसया + सैनिकी शाळा (separate) — user explicitly killed the 'इतर वसतीगृह' bucket; unmatched hostel_name rows (village addresses like 'Sagroli, Tq. Biloli') are skipped in display, still stored (cleanup = task on sync-side whitelist).
- _normalize_hostel_name maps सैनिकी/sainik → 'सैनिकी शाळा'. Hostel fee data comes from FeeDesk assignments−receipts; portal can push hostel_students-only payload directly to prod /api/feedesk-sync to fix counts/fees.
- Aug 2026: hostels list is now module-level CANONICAL_HOSTELS (7 names incl. बालक ग्राम/बालक मंदिर/सेवाश्रम); empty groups shown with 0. hostel_students has academic_year (default '2026-27', startup migration); sync upserts per-year; SANTHA tab has year dropdown 2026-27..2042-43 (_hstYear), APIs take ?year=. New-hostel names map Devanagari-only so old latin junk (balakmandir/savasharm) stays hidden. New hostel => add to CANONICAL_HOSTELS + _normalize_hostel_name only. FeeDesk zip keyword list needs 'सेवाश्रम' (portal side added; zip v1.12 lacks it — bump zip when सेवाश्रम students actually start).

## Hostel-specific FeeDesk fee details
- The SANTHA hostel tab has a separate read-only fee-details view; selecting a hostel and academic year scopes every row to that hostel. A unique GR/admission number within department/year is authoritative even when Marathi/English name aliases differ; reused IDs require secondary identity checks, and ambiguous rows must not receive another student's fees.
- FeeDesk may repeat one student's fee rows. Use itemized fees only when one exact-identity row reconciles to the hostel snapshot; otherwise show the hostel aggregate and leave item types/receipts unavailable. Never drop hostel roster rows to fix matching.
- When investigating blank fee cells, audit the whole selected hostel roster rather than only the names the user cites as examples.
- Print is landscape A4; show hostel name, year/student/page information, and hostel-wide total/paid/balance only on page 1. Continuation pages show table headings and rows without repeating the report header or totals. Calculate aggregate totals from synced HostelStudent fee fields so unmatched per-student FeeDesk rows do not vanish from totals. Keep print pages to at most 30 students, include available receipts, and never mutate synchronized roster or fee amounts.
- In the fixed-height print page's flex layout, do not give the table `height:100%` when the header also occupies page space; it can overflow and place the next page header over the previous page's last rows. Let the table flex into remaining space and verify pagination.
- Long itemized amounts and paid sub-lines can wrap into extra row lines and spill prior-page rows onto the next page. Keep numeric detail cells on one line, omit `.00` only for whole-rupee itemized values, and test pagination with large amounts and receipts.
- Keep this fee printout's text large enough to read; the user said the previous small print font caused reading difficulty.
- For hostel certificates, label a student “No Dues” only when a positive total is confirmed and the synced balance is zero; show due/unknown states honestly. Embed the local Devanagari font and logo in the PDF because the renderer may not fetch the app’s static URLs.
- **Why:** an inaccurate no-dues claim can mislead hostel staff, and local PDF rendering previously dropped Marathi glyphs when it could not fetch the font URL.
- **How to apply:** generate each certificate from the same selected-hostel/year read-only FeeDesk payload; preserve roster counts and fee rows, and test rendered Marathi text plus page count.
- Keep each certificate's signature area and credit footer positioned inside the fixed A4 page box; flowing flex footers can spill onto a second page and create blank pages between students.
- **Why:** even a few millimeters of footer overflow splits one student's certificate and disrupts every following page.
- **How to apply:** reserve signature space and place the footer within the certificate page container; render a multi-student PDF and confirm page count equals student count.
- **Why:** the institution needs hostel-wise fee reports without leaking other hostel, department, or year rows or changing FeeDesk's source data; strict matching hid fees for name aliases and repeated fee-type rows, while aggregate totals still need to include roster students whose detail match is unresolved.
- **How to apply:** derive student rows from the canonical read-only class FeeDesk payload; derive hostel-wide totals from synced hostel rows; verify department/year isolation, alias/duplicate-ID and repeated fee-row matching, and 30-row pages. In print CSS, size the table to the space left after the header, not to the full page height; fit long amount/paid text without clipping or wrapping into overflow.

## Health billing and the FeeDesk roster
Rule: health billing reads `hostel_students` for the hostel tab’s selected academic year and stores charges in a separate billing table. A manually entered name belongs only to that bill; never create or edit a FeeDesk-synced hostel student from the health form.

**Why:** `hostel_students` is the read-only FeeDesk roster, while a billing transaction must persist independently without silently changing the authoritative student list.

**How to apply:** when building health/payment features, resolve selected roster students server-side and keep transaction records separate. A name missing from autocomplete is not permission to alter the master roster. Keep paid/unpaid status and payment timestamps on the billing record, not hostel-fee fields. Mount the Bootstrap billing modal on `document.body` before showing it so tab-pane recovery cannot hide an open dialog.

Hostel fee certificates should show the matching Sanjivni bill-report count, total, paid, unpaid, and latest date separately from FeeDesk. Match linked bills by `student_id`; resolve unlinked manual bills only through a unique exact normalized name+hostel pair. Do not print medical notes.

**Why:** the user wants hospital bills visible on the certificate, while those bills remain a separate read-only ledger and clinical notes are not needed on a fee document.

**How to apply:** add the bill unpaid amount only to the certificate's combined re-entry balance; never write health amounts back to FeeDesk or hostel fee records.

## Billing demo data lifecycle
The current Sanjivani Billing entries are demo data. Preserve them during development; remove only the pre-launch demo billing entries when the user says real use is starting.

**Why:** the user explicitly asked to keep the current demo data for now and clear it when real use begins.

**How to apply:** do not clear demo bills during development or as part of a routine deploy. At go-live, back up and clear only the demo billing records; never delete hostel roster, hostel-fee, or marks data.
