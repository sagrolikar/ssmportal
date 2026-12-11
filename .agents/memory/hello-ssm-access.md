---
name: Hello SSM access scope
description: User-confirmed access boundary for the future cross-school Hello SSM assistant.
---

The initial HELLO SSM audience includes every role listed in the master requirement: parents, students, teachers, reception/office staff, peons, and administrators. This does not give every role access to all records. Teachers receive only role-approved student/academic information; reception and peons only approved timetable/availability information; administrators manage permissions and configuration. Do not expose private student data to anonymous callers.

**Why:** The user chose all roles listed in the master requirement, then explicitly said OTP is not needed and HELLO should use only data already present in the SSM Portal.

**How to apply:** Before enabling live student records, use an existing portal access gate approved by the user. Keep access scoped to allowed information, preserve existing Student Information gates, and never infer teacher location without reliable timetable data. Do not add OTP or a duplicate student database unless the user changes this decision.

For the first iteration, build a clearly labeled interactive demo with synthetic examples only. Do not connect production student, teacher, or timetable records, OTP delivery, or an external AI service until the user reviews the demo and asks to proceed.

**Why:** The user explicitly asked to see a demo first and make later improvements gradually, and emphasized not disturbing any department or current data.

**How to apply:** Keep the demo isolated to its own page/template and a single homepage entry point. Avoid database queries, migrations, and writes in this first iteration; expand only after the user reviews it.
