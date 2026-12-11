---
name: Hello SSM access scope
description: User-confirmed access boundary for the future cross-school Hello SSM assistant.
---

The initial HELLO SSM audience includes every role listed in the master requirement: parents, students, teachers, reception/office staff, peons, and administrators. Do not expose private student data to anonymous callers. For live HELLO student data, the user chose the existing Student Information password gate instead of OTP.

**Why:** The user chose all roles listed in the master requirement, then explicitly said OTP is not needed and HELLO should use only data already present in the SSM Portal.

**How to apply:** Reuse the existing Student Information password session for live student/marks/progress reads; do not add OTP or a new password. Treat the gate as shared access, keep records read-only, and never infer teacher location without reliable timetable data. Do not make student data available to anonymous callers.

The Student Information page is HELLO's source of truth for student records. The user wants HELLO to answer from all information available on that page, with the previously stated exception that HELLO must not disclose a student's mobile number.

**Why:** The user explicitly said student information should come from the Student Information page and asked to make this a standing project rule.

**How to apply:** Read existing records only; do not create a duplicate dataset or modify Student Information records. Reuse the page's password gate and year/department scoping. Never include student mobile values in chat answers, even when present in the source page. If a requested value is absent or ambiguous, say so rather than inventing it.

The first release was a clearly labeled synthetic demo. The user has reviewed it and asked to proceed with the existing-record integration.

**Why:** The user asked to test a demo first, then explicitly asked to do Task #73 after reviewing its behavior.

**How to apply:** Keep HELLO isolated from existing department tabs and data-writing flows. Connect only the read-only sources required for the user's current request; do not add OTP or an external AI service.
