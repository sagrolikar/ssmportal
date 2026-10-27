---
name: FeeDesk → Portal student sync
description: How the offline FeeDesk pushes fee-registered students into the SSM portal; contract, isolation, gotchas, and the कौशल्य display page.
---

# FeeDesk → SSM Portal sync

## Where the FeeDesk lives
- The real FeeDesk app is a SEPARATE Replit project ("Sigma-Fee-Desk", owner martandmayank12), NOT in this repo.
- **Why:** accountants run it offline and it holds the real student/fee data. The in-repo fee folders are demo
  shells with no real tables — user explicitly warned not to wire sync into any of them.
- **How to apply:** the "Synchronize" button must be added inside Sigma-Fee-Desk, not here. This repo only owns the receiving endpoint. The FeeDesk-side app is shipped to the user as versioned zips (v1.4, v1.5, …) — fixes there are patched in the extracted zip and re-zipped, never run in this repo.

## FeeDesk-side (Sigma-Fee-Desk) gotchas seen while patching its zips
- Its `sync_to_portal` route + button live in `app.py` / `templates/index.html`; it uses **stdlib urllib** (no pip deps) and a hardcoded secret (offline PC has no env).
- **Block-name mismatch bug:** index.html wrapped its JS in `{% block scripts %}` but base.html only defines `{% block extra_js %}` → the script (and dashboard charts) never rendered, so the button silently did nothing. Jinja blocks whose name has no matching placeholder in the parent are dropped without error.
- **SSL CERTIFICATE_VERIFY_FAILED:** offline/Windows Python often has no usable root-cert store, so `urlopen` to https ssmportal.net fails verification. Fix: try a verified context (prefer `certifi.where()`), and only on a cert-verify failure retry once with `ssl._create_unverified_context()`. Note urllib wraps the SSL error inside `URLError.reason`, and `HTTPError` is a `URLError` subclass — let HTTPError bubble to the real HTTP handler.

## Receiving endpoint (this repo)
- `POST /api/feedesk-sync` (organization_app.py, def feedesk_sync). No login; auth = shared secret.
- Body JSON: `{secret, department, students:[...]}`. `secret` must equal env `FEEDESK_SYNC_SECRET` else 401. `department` must be in the dept allowlist.
- Routing: नियमित → student_data (विद्यार्थी tab), matched to TeacherLogin by class+division; पॅकेज (fee_category contains 'पॅकेज') → skill_students (कौशल्य tab). Writes always to cur_report_year(). Upsert keys: विद्यार्थी = gr_no within (teacher,class,dept,year) bucket; कौशल्य = (department,name,mobile,student_class,division). Re-sync UPDATES, never deletes. source='feedesk' stamped on synced विद्यार्थी rows.

## कौशल्य (skill students) display
- Synced पॅकेज students land in `skill_students` (SkillStudent model, department-keyed) — the SAME table the SCSHS कौशल्य विकास module reads, so they appear there automatically (no extra wiring needed).
- The कौशल्य count card on the School Report dashboard is **department-wide** (`SkillStudent.count()` by dept), NOT class-scoped — on a single-class teacher dashboard it shows the whole school's package total, which looks inflated next to one class's student count. This is correct, not a dup bug.
- The "Kaushlya" dashboard buttons link to `/school-reports/kaushlya` → route `school_reports_kaushlya` renders `report_kaushlya.html` (read-only table: name/class/division/skill/fees/mobile + per-class & per-skill breakdowns).

## Class fee report
- Legacy FeeDesk's "package" category means the student has any package assignment; its paid/remaining values combine ALL regular and package assignments. The skill table repeats that combined snapshot, not a separate package balance. A category label alone cannot establish the split.
  **Why:** live reports falsely showed regular fees as zero because a combined amount was treated as package-only.
  **How to apply:** require a reconciled category breakdown from the sender for mixed-category students; never infer regular fees from rates or add the skill snapshot to roster totals. Show unavailable splits explicitly while retaining source combined totals.
- Class teachers' fee views must read only the exact active FeeDesk-synced roster for their current username, class, department, and selected academic year. Do not mutate student or fee rows from the report.
  **Why:** the user requires reports to show FeeDesk values without changing any saved student/fee data.
  **How to apply:** compute displayed total as FeeDesk paid + remaining unless FeeDesk provides a canonical total; preserve/display both `fee_category` and `fee_type_name` from sync.
- Student Fee names must match Student Management without translating or rewriting source names. Keep hostel students at the bottom with red rows, but never color an entire row green.
  **Why:** the user explicitly requires the same class roster and corrected full-row green highlighting.
  **How to apply:** use the shared read-only roster name policy and retain source totals.
- The latest requested fee print layout is A4 landscape, with separate regular-fee types, skill fees, totals/paid/balance, and every available receipt number. Fully paid fee-type cells are green; partial payments must remain distinguishable.
  **Why:** the user supplied an Excel example and explicitly changed the earlier portrait layout to landscape.
  **How to apply:** preserve all receipts and actual FeeDesk category/type amounts; do not infer a missing split from a package eligibility label.

## ROUTE GOTCHA: coming-soon placeholders shadow real routes
- `_COMING_SOON_PAGES` (dict near the school_reports dashboard) dynamically `add_url_rule`s a placeholder `coming_soon.html` for each key BEFORE many real routes are defined. **Why it bites:** if you add a real `/school-reports/<key>` route while that key is still in the dict, the placeholder is served instead and your route never runs (no error, just the "coming soon" page).
- **How to apply:** when building out any school-reports sub-page, REMOVE its key from `_COMING_SOON_PAGES` first, then add the real route.

## Teacher edit/delete of feedesk students (DECISION REVERSED July 2026)
- Teachers CAN now edit/delete source=='feedesk' students — the user explicitly asked for it; the earlier read-only guards + lock badge were removed. Note: re-sync from FeeDesk will overwrite teacher edits (upsert by gr_no), so FeeDesk stays the source of truth on conflicts.
- Feedesk rows use alias keys (marathi_name/roll_no/gr_no/father_name_marathi/mobile) that the display reads FIRST — any edit route must update the alias keys too, or edits silently don't show.
- **Excel Upload + नवा विद्यार्थी are LOCKED for SCSHS teachers** (since SCSHS roster now flows from FeeDesk — manual add/upload would duplicate). Locked at BOTH layers: report_students.html shows disabled lock buttons + a warning banner when `is_teacher_access and teacher_department=='SCSHS'`; AND the server routes (add_student_to_class, upload_students) return 403/redirect for that same condition. Department-isolated: other schools' teachers still upload/add normally. teacher_department defaults to 'SCSHS' when unset.
- Any new detailed student page (e.g. कौशल्य) MUST reuse the same auth gate as `/school-reports/students` (require `teacher_logged_in` + teacher_dept == current_dept) and take the department strictly from the session — never default to a real dept like 'SCSHS', or it leaks fee/mobile data to unauthenticated access.

## Duplicate students (July 2026 fix)
- gr_no-only upsert duplicated students when FeeDesk's admission number changed OR old synced rows held placeholder gr ("10C-626" = class-roll) with English names and no aadhaar while new rows carry real gr + Devanagari name + aadhaar.
- Match priority now: gr_no → aadhaar → normalized name (both marathi/english variants; mobile tie-break). Then two dedupe passes on the bucket: (a) same normalized name, needs a positive corroborator (aadhaar/mobile/dob match) and no aadhaar/mobile conflict; (b) cross-script (Devanagari vs Latin) pairs sharing a mobile, exactly-2 only (twins on shared parent mobile → skipped), aadhaar/dob non-conflict. Keeper = row touched by current sync > has-aadhaar; loser only fills keeper's blanks.
- **Why so guarded:** merging two real students corrupts fee/marks data; skipping a merge just leaves a visible duplicate the teacher can delete.
- Dedupe runs INSIDE /api/feedesk-sync only — prod duplicates clear on the next FeeDesk sync after publishing (agent cannot write prod DB).

## Field aliases + Aadhaar guard (July 2026)
- FeeDesk5 sends compulsory Aadhaar/DOB/address but portal showed them blank because payload key names differ per FeeDesk version. Fix: `_pick(s, *aliases)` grabs first non-blank among alias spellings for gr_no/roll/mobile/aadhar/dob/address + many extra fields (gender, village, taluka, district, pin_code, religion, category, email, father/mother, etc.). Sync also logs `sorted(payload[0].keys())` so unknown key names are diagnosable from prod logs.
- **FeeDesk Aadhaar is authoritative** (user-confirmed: entered there from the physical card and used to identify students for fees) — a valid incoming 12-digit Aadhaar OVERWRITES the portal value. Only sanity check: must be 12 digits (`_valid_aadhar`), else dropped. Do NOT add `uid` as an aadhaar alias — it's usually an internal id and would corrupt matching.
- FeeDesk blanks still never erase teacher-entered values.

## Test gotcha
- Routing BROADCASTS to ALL teachers whose class_assigned matches a student's class+division. **Why it matters:** a sync test against a class that already has a real teacher injects test rows into that real teacher's bucket. Always clean up test entries from EVERY bucket (scan all StudentData rows by gr_no marker), not just the temp teacher's, or you leave junk in real data. Same caution for skill_students test rows — delete by a unique marker (e.g. test mobile).


## Per-department Sync Key (July 2026)
- feedesk_sync_keys table (department PK). If a dept has a saved key, /api/feedesk-sync MUST match it (403 otherwise); if none saved, env FEEDESK_SYNC_SECRET is the default fallback. Key lookup failures fail CLOSED (503), never fall back.
- Key managed from प्रशासन (admin) tab card in each education dept dashboard (SCSHS/SCSSV/JBS/MES/TCS/BBA). Rotation requires proving the CURRENT key (saved key or default) — a dept session alone can't rotate, since /dashboard?dept= grants sessions freely.
- **Why:** dashboard direct-access makes session-only auth bypassable; current-key proof is the real gate.

**Prod timeout gotcha:** autoscale deploy run command needs `--timeout 300` on gunicorn (default 30s kills /api/feedesk-sync mid-dedupe → random 500/timeout in FeeDesk). Configured 03-Aug-2026; takes effect on republish.
**FeeDesk payload reality (from prod log 03-Aug-2026):** FeeDesk sends only address, admission_number, caste, division, fee_category, fee_paid, fee_remaining, fee_type_name, mobile, name, roll_number, standard — NO aadhaar/dob/gr/father — blank aadhaar must be fixed in the FeeDesk app itself, not the portal.

## Skill snapshot replace (Aug 2026)
- skill_students is a FULL SNAPSHOT of FeeDesk package students (school confirmed no manual entries): each sync deletes the dept's rows and re-inserts the payload (deduped by name+mobile+skill). Never revert to upsert-by-(name,mobile,class) — class changes created stale duplicate rows that inflated counts/fees for months.
- Prod rows are only refreshed when the school runs a FeeDesk sync; after publishing sync changes, remind the user to re-run FeeDesk sync.
- Stream classes (11th/12th HSC_VOCATIONAL, SCIENCE, ART...): teacher class_assigned suffix that is NOT a single letter is a stream; matched via _feedesk_student_stream(raw standard) vs _feedesk_stream_key(suffix) (both alnum-uppercased). Before this fix such students silently fell into the no_teacher bucket and never reached student_data.

## Duplicate/TC cleanup (Aug 2026)
- FeeDesk v1.10 sends one row per fee record → same student under old+new class; portal sync now has: payload pre-pass (keep highest class per identity), cross-class cleanup, and TC-prune (removes feedesk entries absent from a FULL sync).
- **Identity hierarchy:** aadhaar(12-digit) → full name alone when ≥3 words → name+mobile for shorter names → none. Verified on prod data: 3836/3851 names are 3-word, zero DOB conflicts among same-name multi-class pairs. Stale old copies have BLANK aadhaar (pre-compulsory era) — must match both by aadhaar AND name keys.
- **TC-prune safety:** only runs when incoming ≥100 AND ≥50% of existing UNIQUE feedesk identities (raw entry counts are duplicate-inflated; don't threshold on them). Only source='feedesk' entries ever touched.
- Portal can be synced directly from a FeeDesk sqlite zip: build students payload from `instance/school_fees.db` (hostel = permanent_residence column) and POST to prod /api/feedesk-sync with env secret. Did this Aug 2026: 1608 clean students, removed 1424 stale/TC entries.
- सैनिकी grouping on teacher students page: only hostel values containing 'सैनिकी' group at bottom (user explicitly wants ONLY सैनिकी, not other hostels); student page dict builder must carry the 'hostel' key or grouping silently never fires.

## Marks identity versus roster identity
- **Code-update download caution:** Windows screenshots showed downloaded FeeDesk update archives as 0 KB even though the workspace archives passed integrity checks. Do not claim Windows extraction is fixed just because a repackaged ZIP validates locally.
- **Why:** repeated archive-format changes did not resolve the empty download; transfer and extraction are separate checks.
- **How to apply:** confirm the downloaded file has a nonzero expected size before troubleshooting ZIP compatibility. Keep update source private; never expose it via a public app route.
- The Replit editor also showed 0 B, and the root download copy subsequently measured zero bytes in the workspace while the generated source archive remained intact. Restore from a verified source and check export exclusions; the user's download action was correct. End-to-end transfer success still requires confirmation.
- Repeated binary ZIP copies, changing export exclusions, and a text HTML wrapper all became empty in the editor; do not repeat those workarounds. Failed copies were git-ignored/untracked, while older working archives were tracked. The next delivery uses a non-ignored, explicitly staged ZIP, verified byte-for-byte from the Git index. User download success remains unconfirmed; do not present the suspected tracking cause as proven.
- FeeDesk-era marks can contain a different numeric identity from the current roster `roll_no`, and old/new identities may coexist for one student.
- **Why:** matching reports only by numeric roll produced duplicate/stale rows and split the सैनिकी group even though विद्यार्थी व्यवस्थापन and marks entry looked correct. Real FeeDesk rosters can also assign the same stored roll to two current students, causing dictionary overwrite.
- **How to apply:** report aggregation must anchor to each current roster row, not a roll-keyed set. Prefer exact roll only when unique; disambiguate duplicate rolls by unique order-insensitive full name. Choose the most complete marks identity (freshness breaks ties), exclude unresolved marks-only rows, and keep every duplicate-roll roster row visible even when only one has marks.
