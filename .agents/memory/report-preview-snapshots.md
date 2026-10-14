---
name: Report preview data privacy
description: Scope, privacy, and freshness rules for anonymized school-report preview snapshots.
---

Development report snapshots contain class/subject and class-division-subject aggregates only, never student names, roll numbers, or individual marks. Mark them clearly as snapshots with capture time, including on printouts. Published reports must continue using the real database, not preview snapshots.

**Why:** The user wants to check reports without publishing each change and selected an anonymized live-data snapshot, not copying identifiable student records.

**How to apply:** Match snapshots to department, academic year, report group and exam. Invalidate them when calculation code changes so stale aggregates cannot hide a calculation regression. Keep fixture data out of published builds and Git. A snapshot is not a live feed; refresh it read-only when new source data is needed.
