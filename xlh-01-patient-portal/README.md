# XLH-01 — Patient Portal

External patient-facing web app for viewing appointments, messaging care teams, and account self-service.

## Run locally

```bash
cd xlh-01-patient-portal
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

The app runs at http://localhost:5001. On first run it automatically creates `data/xlh01.db` from `schema.sql` and populates it with synthetic seed data (see `seed.py`).

All seeded patient accounts use the password `Password123!` (see `seed.py` for generated emails).

To reset to a clean seeded state, delete `data/xlh01.db` and restart the app.

## Run with Docker

From the repo root: `docker compose up --build patient-portal` (or `docker compose up --build` to run all five apps at once — see the root `README.md`). The `data/` directory is a Docker volume, so seeded data persists across container restarts.
