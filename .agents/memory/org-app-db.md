---
name: organization_app.py db instance gotcha
description: Why Model.query fails inside organization_app routes and what to use instead.
---

# organization_app.py uses its OWN SQLAlchemy instance

`organization_app.py` creates its own `db = SQLAlchemy(app)` (near the top of the
file). `models.py` defines a SEPARATE `db` instance that is NOT bound to this app.

**The trap:** importing a model and calling `Model.query` (e.g.
`StockItem.query.get(id)`) inside an `organization_app.py` route raises at runtime:
`RuntimeError: The current Flask app is not registered with this 'SQLAlchemy'
instance` — because that query goes through `models.db`, which `init_app` was never
called on for this app.

**How to apply:** In `organization_app.py` routes, read/write via raw SQL using the
app's own session: `db.session.execute(text("SELECT ... FROM stock_items WHERE id = :id"), {...})`.
This is the pattern the rest of the file already uses (e.g. the
`get-department-stock` / `get-stock-item` routes). Date formatting in those queries
uses Postgres `to_char(...)` — prod and the dev container are both PostgreSQL, so
that is safe here (SQLite would choke, but this app does not run on SQLite in
practice).
