# XLH-03 — Scheduling API

External JSON REST API used by the Patient Portal (and other client apps) to look up providers and manage appointments.

## Run locally

```bash
cd xlh-03-scheduling-api
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

The API runs at http://localhost:5003. On first run it automatically creates `data/xlh03.db` from `schema.sql` and populates it with synthetic seed data (see `seed.py`).

## Auth

Requests are authenticated with a bearer token representing an individual patient:

```
Authorization: Bearer tok-1000
```

Seeded demo tokens are `tok-1000` through `tok-1009` (10 patients — see `seed.py`).

## Endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/api/providers` | List providers (no auth required) |
| GET | `/api/appointments` | List the authenticated patient's appointments |
| POST | `/api/appointments` | Create a new appointment for the authenticated patient |
| GET | `/api/appointments/<id>` | Get a single appointment by ID |
| PATCH | `/api/appointments/<id>` | Update fields on an appointment |

### Example

```bash
curl http://localhost:5003/api/appointments -H "Authorization: Bearer tok-1000"
```

To reset to a clean seeded state, delete `data/xlh03.db` and restart the app.

## Run with Docker

From the repo root: `docker compose up --build scheduling-api` (or `docker compose up --build` to run all five apps at once — see the root `README.md`). The `data/` directory is a Docker volume, so seeded data persists across container restarts.
