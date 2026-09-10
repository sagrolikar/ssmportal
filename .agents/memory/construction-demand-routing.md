---
name: Construction demand routing
description: Durable routing rule for बांधकाम material requests submitted from the SANTHA construction tab.
---

बांधकाम विभागाची खरेदी मागणी `CONSTRUCTION` department codeने जतन करायची; ती `SANTHA` म्हणून मिसळायची नाही. Purchase committee views, filters, and exports display that code as बांधकाम विभाग.

**Why:** बांधकाम हा SANTHA dashboardमधील protected internal tab आहे, पण त्याच्या साहित्याच्या मागण्या committeeला स्वतंत्रपणे ओळखता आणि filter करता आल्या पाहिजेत.

**How to apply:** Reuse the existing department-demand API/modal flow, set `dept_code=CONSTRUCTION` only from the construction tab, and add the display mapping everywhere committee demands are formatted or exported.