---
name: Stock item barcode / QR feature
description: How the SANTHA warehouse barcode column and scannable item-detail page work.
---

# Stock item barcode / QR (SANTHA warehouse)

The "स्टॉक व्यवस्थापन - Edit/Delete" table (renderer `mgmtRenderPage` in
`templates/simple_org_dashboard.html`) has a बारकोड column. Each row's barcode
button opens `#stockBarcodeModal` (`showStockBarcode(id)`), showing a QR image +
download link + a label|value detail table built from the cached row
(`window.mgmtItemsById`).

- The "barcode" is a **QR code** (not a 1D barcode) — only QR reliably opens a URL
  when scanned by a generic phone camera. Backend route `/api/stock/barcode/<id>`
  (qrcode lib) encodes `url_for('stock_item_detail', _external=True)`; `?download=1`
  sends it as an attachment.
- Scanning opens `/stock-item/<id>` (`templates/stock_item_detail.html`), a PUBLIC
  read-only page showing that one item's full stock info with a close button.
  Missing id renders a graceful "वस्तू सापडली नाही" page, not a 500.
- **Why public:** scanning a physical item's sticker must show its details
  immediately to anyone — matches the app's existing unauthenticated-dashboard
  model. Only that single item's data is exposed.
- Additive only: a new column + button + modal + two routes + one template. No
  existing column/row/route changed; nothing deleted.

**Two loaders feed the modal:** the mgmt table is populated by EITHER
`/api/get-department-stock/<dept>` (full) OR `/api/stock/<dept>?location=` (sub-dept
filtered) — both write into `window.mgmtItemsById`. Any field the modal shows
(e.g. `department`) must be added to BOTH route dicts or it appears for only one
loader. Neither route's SELECT returns `department` originally (it's the route
param), so add `'department': department` literally.

**Labelled download:** `/api/stock/barcode/<id>` composes a PIL canvas (English
caption "SSM CENTRAL STOCK / Product Details Barcode" + "Item ID: N" + ascii item
name) above the QR, plus a small detail line BELOW the QR in the format
विभाग/उप-विभाग/वस्तूचे नाव-संख्या/खरेदी दिनांक (department/location/item_name-qty/DD-MM-YYYY),
char-wrapped so a long value does not blow up the image width.

**Devanagari rendering:** the title/Item-ID captions still use PIL's bitmap
`load_default` (ASCII only), but the detail line uses a bundled TTF at
`static/fonts/NotoSansDevanagari-Regular.ttf` (Noto Sans Devanagari, downloaded
from Google Fonts) via `ImageFont.truetype`, so Marathi locations/item names render
correctly. The system images carry only DejaVu (no Devanagari) — that is why the
font had to be bundled into the repo. To render Marathi on any PIL image, load this
TTF, not `load_default`.

**Flicker gotcha:** the warehouse pane is `<div class="tab-pane fade" id="warehouse">`
and the dashboard runs periodic tab/enforce re-renders (preserveCurrentTabState 3s,
forceTabActivation 10s, enforce* 800ms). A Bootstrap modal nested inside that
`.fade` pane flickers on/off ("display band चालू"), making its QR image impossible
to download. Fix: in `showStockBarcode`, `document.body.appendChild(modalEl)` before
`modal.show()` so the modal is top-level and immune to pane toggling. Any future
modal placed inside a dept tab-pane needs the same relocation.
