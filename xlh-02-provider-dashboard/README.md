# XLH-02 — Provider Dashboard (EHR)

Internal, VPN-only web app used by clinical staff to view and update patient charts.

## Run locally

```bash
cd xlh-02-provider-dashboard
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

The app runs at http://localhost:5002. On first run it automatically creates `data/xlh02.db` from `schema.sql` and populates it with synthetic seed data (see `seed.py`).

Seeded staff accounts (all use password `ClinicStaff!2024`):

| Username | Role |
|---|---|
| dr.chen | clinician |
| dr.alvarez | clinician |
| n.johnson | nurse |
| fd.osei | front_desk |

To reset to a clean seeded state, delete `data/xlh02.db` and restart the app.

## Run with Docker

From the repo root: `docker compose up --build provider-dashboard` (or `docker compose up --build` to run all five apps at once — see the root `README.md`). The `data/` directory is a Docker volume, so seeded data persists across container restarts.
