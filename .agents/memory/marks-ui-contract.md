---
name: Marks UI and report API contract
description: Non-obvious frontend rules for reliably reloading and saving unit-test marks.
---

Marks/report APIs may expose collision-free positional keys such as `unit_subject_1` with a separate subject-label map. Frontends must resolve a selected Subject Management label through that returned map rather than reconstructing legacy field names.

**Why:** Saved marks were committed successfully but appeared missing after reload because the result-entry page searched an old subject key. Also, visual सैनिकी group separators are table rows; treating every `<tr>` as a student caused the save handler to throw before sending any request or popup.

**How to apply:** Use the API's subject-label mapping whenever reading marks. When collecting table rows for save/edit/delete, select the required student input or marker and skip separator/summary rows. Keep collection inside error handling so the user always receives success or failure feedback.