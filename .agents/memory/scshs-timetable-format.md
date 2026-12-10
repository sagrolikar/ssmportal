---
name: SCSHS timetable upload format
description: Final row layout for uploading SCSHS weekly teacher assignments.
---

Use the existing assignment columns with Monday through Saturday appended. One row represents one teacher, class, division, and subject assignment. Each weekday cell lists the periods scheduled that day as comma-separated numbers from 1 to 8. `Class Timing` maps each period number to its own time range, so a row can describe multiple periods with different times.

**Why:** The user chose the six-day template and explained that one teacher may teach the same class in several periods with different clock times.

**How to apply:** Keep the weekday period lists and period-specific time map when integrating uploaded schedules into Student Information. Older uploads without weekday fields should remain readable; uploads are versioned rather than overwriting the archived file.
