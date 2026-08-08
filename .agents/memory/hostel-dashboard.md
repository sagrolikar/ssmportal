---
name: SANTHA hostel dashboard modules
description: वसतीगृह dashboard — generic CRUD registry, assign/capacity gotchas, meals upsert
---
- All hostel dashboard modules (rooms/assign/rectors/leaves/health/meals/complaints/notices) go through ONE generic endpoint /api/santha/hostel/<module> driven by _HOSTEL_CRUD registry (Model + field whitelist). Add new modules there, not new routes.
- **Gotcha:** the generic handler does db.session.add(r) BEFORE validation; any validation query triggers autoflush and inserts r prematurely. Wrap validation queries in `with db.session.no_autoflush:` (fresh each time — do NOT store the ctx manager) and use `db.session.flush([old])` to delete-before-insert around unique constraints.
- Room assignment: one room per student (uq_hostel_room_student), capacity enforced server-side, room delete cascades assigns manually (no FKs).
- Meals upsert by day+meal_type BEFORE creating a new row (dup-check-after-add was broken).
- Frontend: generic hostelModRender/Draw/Save/Delete driven by _hstModCfg in simple_org_dashboard.html; sidebar buttons are plain onclick (no data-bs-toggle).
- Student/fee data still comes ONLY from FeeDesk sync `hostel_students` payload key — FeeDesk repl must send it or lists stay empty.
- SANTHA hostel dashboard shows ONLY 4 groups: सरदार/समर्थ/अनुसया + सैनिकी शाळा (separate) — user explicitly killed the 'इतर वसतीगृह' bucket; unmatched hostel_name rows (village addresses like 'Sagroli, Tq. Biloli') are skipped in display, still stored (cleanup = task on sync-side whitelist).
- _normalize_hostel_name maps सैनिकी/sainik → 'सैनिकी शाळा'. Hostel fee data comes from FeeDesk assignments−receipts; portal can push hostel_students-only payload directly to prod /api/feedesk-sync to fix counts/fees.
