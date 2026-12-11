---
name: Hello SSM access scope
description: User-confirmed access boundary for the future cross-school Hello SSM assistant.
---

The initial HELLO SSM audience includes every role listed in the master requirement: parents, students, teachers, reception/office staff, peons, and administrators. This does not give every role access to all records. Parents may access only verified children; students only their own permitted records; teachers only role-approved student/academic information; reception and peons only approved timetable/availability information; administrators manage permissions and configuration. Keep access authenticated and role-scoped; never expose private student data to anonymous callers.

**Why:** The user chose all roles listed in the master requirement for the first release, while that requirement also specifies role-based restrictions and parent/student identity verification.

**How to apply:** Verify the caller's role and relationship before each read. Parent OTP/child association and student/staff authentication must be established before returning personal or academic records. Keep cross-school lookup restricted by role, preserve existing Student Information gates, and never infer teacher location without reliable timetable data.
