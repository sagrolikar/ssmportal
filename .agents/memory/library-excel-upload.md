---
name: Library Excel upload (ग्रंथालय)
description: How the library books Excel upload/template works and a dangerous duplicate-JS-definition trap in the dashboard template.
---

# Library books Excel upload
- Books live in browser localStorage ('scssv_library_books'), NOT the DB — deliberate, existing architecture. Backend only parses: GET /api/library/books-template (xlsx) + POST /api/library/parse-books-excel (strict 14-col bilingual header, mismatch → 400 "format data missing pls try", returns rows JSON; frontend merges into localStorage).
- Each Excel row = ONE book (quantity/available default 1); fields book_no/subject/title/author/publisher/price/source/bill_no/bill_date/vendor/isbn/location/language/remarks.

## DANGEROUS trap: duplicate JS function definitions
- simple_org_dashboard.html contains DUPLICATE definitions of library functions (showAllBooks, downloadLibraryTemplate ~line 21k AND ~39k). The LATER definition wins at runtime — always edit the LAST copy (rindex), never str.index/first match.
- **Why:** a slice edit anchored with .index() once matched the first copy and silently deleted ~18,000 lines between anchors. Always assert slice length is small (j-i < few KB) and check `git diff --stat` after any python slice edit on this file.
