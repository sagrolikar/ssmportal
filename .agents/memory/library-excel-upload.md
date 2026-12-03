---
name: Library (ग्रंथालय) SCSSV
description: Library books now live in server DB (library_books/library_transactions); override-script pattern in the dashboard template; duplicate-JS trap.
---

# Library books — server DB (Aug 2026 rework)
- Books/transactions persist in DB tables `library_books` + `library_transactions` (dept-scoped, default SCSSV via `_library_dept()`), NOT localStorage anymore. `/api/library/*`: books (GET paginated 50/page, q search, only=available; POST add), stats, find-book, issue, return, transactions, export-books (xlsx), parse-books-excel (parses 14-col header AND saves; dedupe dept+book_no+title).
- Frontend: a `<script>` block appended at the very END of simple_org_dashboard.html redefines all library JS functions API-based — relies on last-definition-wins over the old localStorage copies (~line 20k & 39-40k). Any future library JS change goes in that END block, not the old copies. It also clears old localStorage keys (scssv_library_books etc., incl. demo books) on load.
- New-book form fields = the 14 Excel columns (ids bookNo/bookSubject/.../bookRemarks + bookQuantity). Issue modal uses `issueBookKey` text input (ISBN/BOOK-NO/title); return modal fills `returnBookSelect` from issued transactions via `loadIssuedForReturn()`.
- Library issue/return student search uses all active `StudentData` class rows for the selected department and current academic year; search each name component or Aadhaar. Store a keyed HMAC identity for history, never raw Aadhaar. Reports include issued and returned transactions; each report row opens the student's past transactions, including legacy exact-name+class matches.

**Why:** the user needs every current class roster searchable and the full issue/return history per student, without copying Aadhaar into library transaction rows.

**How to apply:** preserve the source teacher rosters as read-only; match history by keyed identity when present and only join legacy rows when exact name plus class disambiguate them.

## Sainiki staff borrowers
- Teachers and other employees are separate Library borrowers from students; keep only staff ID, name, designation, and unit in the library directory, and keep employee transactions out of student history.
- Excel uploads upsert by staff ID. If an ID is missing, exact name + designation is the fallback; same-name/same-role records need an ID to avoid merging identities. Uploads never remove staff who are absent from the sheet.

**Why:** the library needs employee checkout history without coupling it to HR records or exposing unrelated employee data.

**How to apply:** keep the staff list department-scoped, treat the employee number as the stable key, and filter each history by reader type plus its keyed identity.

## Modal flash trap (dashboard-wide)
- Modals defined inside a `.tab-pane` in simple_org_dashboard.html FLASH (open-close frame) because background intervals (ssmDedupeActivePanes 1.5s, forceTabActivation 10s, preserve/restore tab state) toggle pane classes. Fix: on DOMContentLoaded `document.body.appendChild(modal)` to move them out of the pane. Also never attach a second bootstrap.Modal instance to the same element (old initializeSearchModal did — now a no-op override).
- Live search: use a request sequence counter so a late (stale) response never overwrites a newer render.

## DANGEROUS trap: duplicate JS function definitions
- simple_org_dashboard.html contains DUPLICATE definitions of library functions. The LATER definition wins at runtime — always edit/append the LAST copy.
- **Why:** a slice edit anchored with .index() once matched the first copy and silently deleted ~18,000 lines between anchors. Always assert slice length is small and check `git diff --stat` after any python slice edit on this file.
