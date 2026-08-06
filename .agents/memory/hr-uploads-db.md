---
name: HR uploads live in the DB
description: Employee photo/Aadhaar/PAN images must be stored in hr_employee_files (DB), never on disk
---
Rule: any user-uploaded file that must survive on ssmportal.net goes into the database (or object storage) — NOT static/uploads. Employee photo/aadhaar/pan images live in `hr_employee_files` (unique emp_pk+kind, JPEG re-encoded via `_hr_compress_photo`) and are served by `/hr/emp-file/<emp_pk>/<kind>` (session + dept auth).

**Why:** Autoscale deployment filesystem is wiped on every restart/scale — prod employee photos saved to /static/uploads 404'd everywhere; the originals were unrecoverable.

**How to apply:** New upload features on this portal must write blobs to a DB table with a serving route; a startup-migration block imports any legacy `/static/uploads/%` paths and blanks dead ones.
