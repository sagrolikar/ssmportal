---
name: Deployment boot speed / healthchecks
description: Why production healthchecks failed and the fast-boot rule for this app.
---

# Fast-boot rule
- Autoscale healthcheck hits `/` shortly after start; if app import is slow, deploy is marked "not live" (users see "This app isn't live yet" / dead custom domain).
- **Why:** import once took ~27s — top-level weasyprint import (~5s) + module-level db.create_all + idempotent migration ensures (~20s of DB round trips).
- **How to apply:** keep heavy libs (weasyprint) imported lazily inside routes; keep startup DB setup/migrations in the background daemon thread (_run_startup_db_setup) — never move them back to synchronous module level. This applies to ALL THREE entry files: organization_app.py, app.py (fee app create_all+create_default_data), and main.py — each once had its own synchronous module-level DB setup. Migrations must stay idempotent (they may run once per worker).
- Domain ssmportal.net is purchased THROUGH Replit (auto-renew, provider=Replit); its DNS panel showing "No results found" is normal — Replit manages records. If status stuck at "Verifying", contact Replit Support.

- Even with fast import, the first `/` request can stall on a cold prod DB connection; the before_request fast-path (Go-http-client UA → instant OK) exists to keep healthchecks sub-ms. Do not remove it.
