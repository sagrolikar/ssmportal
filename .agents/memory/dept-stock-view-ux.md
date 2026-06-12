---
name: Department stock-view UX (search + pagination)
description: How the per-department stock tabs share one generic search/pagination helper in simple_org_dashboard.html
---

# Department stock-view shared helper

All department stock tabs in `templates/simple_org_dashboard.html` use ONE generic
client-side helper (`deptStockSetup/deptStockSearch/deptStockRenderPage/
deptStockRenderPagination/deptStockGoToPage`, `DEPT_PAGE_SIZE=40`, state in
`window.__deptStock`). Each tab's data-load function calls `deptStockSetup(key, items, opts)`
with a `rowBuilder` callback; opts carry the per-tab element IDs
(tableBodyId, countId, searchId, searchCountId, optional locationFilterId,
pageInfoId, paginationId, colspan).

Wired keys: `main` (school/Universal), `hostel` (SANTHA), `health`,
`construction`, `scssvhostel` (SCSSV). Info line format:
`एकूण X वस्तू | दाखवत आहे A ते B`. Search filters name/category/location/
sub_department/supplier/remark.

**Why:** User wanted SCSHS warehouse-style UX replicated on every dept tab; a single
helper keeps tabs consistent and avoids per-tab duplication while respecting strict
department isolation (helper state is keyed per department).

**How to apply:** To add this UX to a new stock tab, give the tab a search input +
searchCount small + pageInfo div + pagination `<ul>`, add a टिप्पणी column to the
header, and call `deptStockSetup` from that tab's loader with a rowBuilder. Keep the
टिप्पणी/remark column READ-ONLY (`<small>` text) — only the SANTHA warehouse mgmt view
may edit remarks.

**Gotcha:** The SCSSV hostel tab (`viewHostelStock`) historically had two bugs fixed
during this work — it wrote rows to `hostelStockTableBody` (SANTHA's) instead of
`hostelStockTableBody2`, and its location dropdown called `filterHostelStock`
(SANTHA's) instead of `filterScSSVHostelStock`. When touching hostel tabs, verify
SANTHA vs SCSSV element IDs are not crossed. Legacy `filterMainStock` is now unused
(superseded by helper) but left in place.
