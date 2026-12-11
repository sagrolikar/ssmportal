---
name: Hello SSM access scope
description: User-confirmed access boundary for the future cross-school Hello SSM assistant.
---

The initial HELLO SSM audience includes every role listed in the master requirement: parents, students, teachers, reception/office staff, peons, and administrators. Do not expose private student data to anonymous callers. For live HELLO student data, the user chose the existing Student Information password gate instead of OTP.

**Why:** The user chose all roles listed in the master requirement, then explicitly said OTP is not needed and HELLO should use only data already present in the SSM Portal.

**How to apply:** Reuse the existing Student Information password session for live student/marks/progress reads; do not add OTP or a new password. Treat the gate as shared access, keep records read-only, and never infer teacher location without reliable timetable data. Do not make student data available to anonymous callers.

For the first iteration, build a clearly labeled interactive demo with synthetic examples only. Do not connect production student, teacher, or timetable records, OTP delivery, or an external AI service until the user reviews the demo and asks to proceed.

**Why:** The user explicitly asked to see a demo first and make later improvements gradually, and emphasized not disturbing any department or current data.

**How to apply:** Keep the demo isolated to its own page/template and a single homepage entry point. Avoid database queries, migrations, and writes in this first iteration; expand only after the user reviews it.
