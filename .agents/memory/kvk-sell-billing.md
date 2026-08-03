---
name: KVK Sell billing module
description: KVK dept UNITs/Sell sub-tab structure, billing rules (v2), and control boundaries
---

# KVK विभाग (UNITs) + Sell (खरेदी/विक्री) module

- KVK tab "ड्रोन व सामग्री भाडे" was RENAMED to "विभाग ( UNITs )" and "नर्सरी रोपवाटिका"
  to "Sell ( खरेदी / विक्री विभाग )" — but the original Bootstrap tab ids
  (`drone-rental`, `nursery-billing`) were kept on purpose so existing tab JS keeps working.
  Do not change these ids when renaming labels.
- Old drone and nursery demo content is preserved inside collapsed `<details>` blocks
  within the new panes (user rule: never delete existing content).
- Sell billing rules (user-specified): unit names in the bill's "Name of the Unit"
  dropdown come ONLY from the Superviser sub-tab; bill edit/delete is exposed ONLY in
  the Superviser sub-tab (server allows any KVK-context session — control is UI-level);
  GST number is optional via checkbox.
- `kvk_bills.bill_no` is UNIQUE with commit-retry allocation — keep it that way, or
  concurrent creates issue duplicate bill numbers. Dev DB got the unique index via a
  manual `CREATE UNIQUE INDEX` because create_all won't alter an existing table.

## v2 (July 2026)
- Superviser-managed masters: unit `code` shortcut, unit-wise products, banks with QR
  image (uploads under static/uploads/kvk_banks/), flat location master
  (state/district/taluka/village), and custom extra bill-form fields.
- User-facing bill number = `bill_code` = KVK-<unit code>-<nnnn>, derived from the
  FIRST item's unit (fallback GEN); recomputed on bill edit. Internal `bill_no` stays
  the plain unique integer.
- Custom-field values live in `KvkBill.extra_json` (dict keyed by field label);
  Online-mode bank QR is resolved at read time from `bank_name`.
- Location dropdowns cascade fully client-side from one flat list; add-village uses a
  prompt() chain then POST /api/kvk/locations.
- Print: A5 @page, two copies in one window (Customer Copy then Office Copy) with
  page-break-after; Online bills embed the selected bank's QR image.
- **Gotcha:** deleting a KvkUnit must bulk-delete its KvkProducts BEFORE
  db.session.delete(unit) — reversed order hits a Postgres FK violation (500).

## Sub-tab password locks
- Per-sub-tab creds in kvk_tab_creds (8 sub-tabs + 'super-admin' = एडमिन tab itself; admin cred always reseeded at startup, removal blocked — prevents lockout).
- Server-side guards on mutation/report routes; unlock token derived from password hash so rotation invalidates sessions; page load auto-relocks all tabs.
- Legacy initializeTabAuthentication strips data-bs-toggle/target from main tab buttons → bootstrap shown.bs.tab never fires AND inner pill panes get deactivated by its showTabContent. Never rely on tab events or data-bs-target selectors for KVK main tabs — use the global setInterval polling pattern to restore first inner pane.

## Nested tabs must be pills
A global `initializeTabAuthentication()` strips `data-bs-toggle="tab"` from ALL such buttons at load and replaces clicks with `showTabContent()` which removes show/active from EVERY `.tab-pane` on the page — clicking a nested "tab" collapses parent panes ("thrown out" bug).
**Why:** legacy tab-password system assumes only top-level tabs exist.
**How to apply:** any sub-tab inside a KVK (or other dept) pane must use `data-bs-toggle="pill"` (nav-pills), never "tab".

## Production input sheet (UNITs tab)
- उत्पादन व्यवस्थापन इनपुट शीट rendered by one reusable JS fn into containers kvkProdSheet_{demo,farm,garment}; tractor & education panes excluded.
- Models KvkProductionBatch (materials_json, batch_no BATCH-YYYY-MM-NNN monthly seq) + KvkProdDispatch (sent-to-sell qty).
- Both GET and POST /api/kvk/production-batches must pass _kvk_tab_guard for the unit's tab key — read path leaks locked-tab data otherwise.
- Sell bills carry no unit-tab info: sales summary is informational (product-name match across all KvkBill items) and must NOT feed per-tab availability math (available = produced − dispatched only).
- Sub-unit/product dropdowns reuse window.KVK_DEMO_PRODUCTS for all three sheets.

## स्टोअर हाऊस (Store House)
- KVK-only main tab (store-house-tab → #store-house-content, plain data-bs-toggle="tab"); JS in inline IIFE, entry window.kvkStoreInit().
- Flow: उत्पादन send-to-sell now creates finished IN movement into store; store OUT ("Input Shop कडे द्या") sends to sell dept. Stock changes ONLY via movements; OUT blocks negative stock; item row locked with_for_update.
- Tab guard key: 'kvk-store-house' (lockable from एडमिन tab like other KVK tabs).

## प्रमुख डॅशबोर्ड (Head Dashboard)
- Lives inside KVK एडमिन tab as DEFAULT-active pill (#kvk-admin-head-dash); read-only aggregate of production+store+sales; period=month/all; guard key 'super-admin'; auto-inits when admin pane opens.

## Production sheet per-sub-unit login (Aug 2026)
- उत्पादन इनपुट शीट boxes 2/3/4 + history are hidden until the selected Sub Unit logs in (username = sub-unit name, password hardcoded '123' for now — school will ask to change later).
- Server side: /api/kvk/prod-unit-login stores 'unitTab|subUnit' keys in session['kvk_prod_units']; production-batches GET(with sub_unit param)+POST require that key, so units can't read/write each other's batches.
- Update: username is prefilled readonly (= sub-unit name), only password typed. Per-sub-unit passwords in kvk_prod_unit_creds (hashed); no row → default '123'. Admin card in KVK एडमिन → पासवर्ड व्यवस्थापन (kvkLoadProdUnitCreds) lists KVK_DEMO_PRODUCTS keys. production-batches GET now REQUIRES sub_unit+login and scopes summary sums to sub_unit.
- Update 2: single-login rule — session['kvk_prod_unit'] holds ONE 'tab|subunit' key; login to a 2nd unit returns 409 until /api/kvk/prod-unit-logout; sheet has युनिट लॉगआउट button in gated section.
