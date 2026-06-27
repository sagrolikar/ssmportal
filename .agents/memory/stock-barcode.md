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
