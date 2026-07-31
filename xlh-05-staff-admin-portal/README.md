# XLH-05 — Staff Admin Portal

Internal tool for IT/HR to manage employee accounts. Intended to be reachable only from the internal network, but currently misconfigured to also be reachable externally (see the root asset inventory).

## Run locally

```bash
cd xlh-05-staff-admin-portal
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

The app runs at http://localhost:5005. On first run it automatically creates `data/xlh05.db` from `schema.sql` and populates it with synthetic seed data (see `seed.py`).

Seeded employee accounts all use the password `StaffPortal!2024` (see `seed.py` for usernames), plus one additional built-in account carried over from the portal's original setup.

To reset to a clean seeded state, delete `data/xlh05.db` and restart the app.

## Run with Docker

From the repo root: `docker compose up --build staff-admin-portal` (or `docker compose up --build` to run all five apps at once — see the root `README.md`). The `data/` directory is a Docker volume, so seeded data persists across container restarts.
