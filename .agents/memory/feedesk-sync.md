---
name: FeeDesk → Portal student sync
description: How the offline FeeDesk pushes fee-registered students into the SSM portal; contract, isolation, gotchas.
---

# FeeDesk → SSM Portal sync

## Where the FeeDesk lives
- The real FeeDesk app is a SEPARATE Replit project ("Sigma-Fee-Desk", owner martandmayank12), NOT in this repo.
- **Why:** accountants run it offline and it holds the real student/fee data. The in-repo fee folders
  (FeeManagementSystem_Offline_Complete = demo shell with no real tables; FeeManagementSystem_WithData;
  standalone_fee_app.py) are NOT the live FeeDesk — user explicitly warned not to wire sync into any of them.
- **How to apply:** the "Synchronize" button must be added inside Sigma-Fee-Desk, not here. This repo only owns the receiving endpoint.

## Receiving endpoint (this repo)
- `POST /api/feedesk-sync` (organization_app.py, def feedesk_sync). No login; auth = shared secret.
- Body JSON: `{secret, department, students:[...]}`. `secret` must equal env `FEEDESK_SYNC_SECRET` (set as Replit Secret) else 401. `department` must be in FEEDESK_SYNC_DEPTS allowlist.
- Per student keys read: name(req), standard, division, admission_number(or gr_no), roll_number(or roll_no),
  mobile(or mobile_number), fee_category ('नियमित फी'/'पॅकेज फी'), fee_type_name, fee_paid, fee_remaining,
  optional father_name/mother_name/address/caste/english_name/student_id.
- Routing: नियमित → student_data (विद्यार्थी tab), matched to TeacherLogin by class+division; पॅकेज (fee_category contains 'पॅकेज') → skill_students (कौशल्य tab).
- Writes always to cur_report_year() (auto year listener). Upsert keys: विद्यार्थी = gr_no within (teacher,class,dept,year) bucket; कौशल्य = (department,name,mobile,student_class,division). Re-sync UPDATES, never deletes. source='feedesk' stamped on every synced student.

## Teacher read-only guards
- source=='feedesk' students cannot be edited/deleted by teachers: guards in edit_student_data,
  delete_student_from_main_data, delete_students_bulk; template report_students.html hides buttons + shows "फी कार्यालय" lock badge.
- **Why:** only the accountant edits in FeeDesk then re-syncs; teachers must not diverge the data.
- Legacy delete routes (delete_student_exam_participation #11342, delete_student_api #14101) act on temp_uploads/*.json (NOT the StudentData DB) and/or are admin-only, so they cannot reach synced students — intentionally left unguarded.

## Test gotcha
- Routing BROADCASTS to ALL teachers whose class_assigned matches a student's class+division.
  **Why it matters:** a sync test against a class that already has a real teacher (e.g. SCSHS 5th A → 'sudhakar')
  injects test rows into that real teacher's bucket. Always clean up test entries from EVERY bucket (scan all
  StudentData rows by gr_no marker), not just the temp teacher's bucket, or you leave junk in real data.
