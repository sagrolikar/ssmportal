---
name: KVK Sell billing module
description: KVK dept UNITs/Sell sub-tab structure, billing rules, and control boundaries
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
  GST number is optional via checkbox; bill print follows the paper sample
  (Customer Copy, Total in Words in English, Cash/Bank + UTR/Cheque).
- `kvk_bills.bill_no` is UNIQUE with commit-retry allocation — keep it that way, or
  concurrent creates issue duplicate bill numbers. Dev DB got the unique index via a
  manual `CREATE UNIQUE INDEX` because create_all won't alter an existing table.
