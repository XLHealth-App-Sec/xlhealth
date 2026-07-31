# XLH-04 — Billing & Claims Service

Internal JSON backend service for submitting insurance claims, checking payer eligibility, and bulk-importing claims from the legacy billing system.

## Run locally

```bash
cd xlh-04-billing-service
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

The service runs at http://localhost:5004. On first run it automatically creates `data/xlh04.db` from `schema.sql` and populates it with synthetic seed data (see `seed.py`).

## Endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/api/payers` | List registered insurance payers |
| GET | `/api/claims` | List all claims |
| POST | `/api/claims` | Submit a new claim |
| GET | `/api/claims/<id>` | Get a single claim |
| POST | `/api/claims/<id>/verify-eligibility` | Check eligibility with the claim's payer |
| POST | `/api/claims/import` | Bulk-import a YAML batch of claims |

### Example

```bash
curl -X POST http://localhost:5004/api/claims \
  -H "Content-Type: application/json" \
  -d '{"patient_name":"Test Patient","patient_ssn":"123-45-6789","insurance_id":"XLH-INS-999","payer_id":1,"procedure_code":"99213","amount":150.00}'
```

To reset to a clean seeded state, delete `data/xlh04.db` and restart the app.

## Run with Docker

From the repo root: `docker compose up --build billing-service` (or `docker compose up --build` to run all five apps at once — see the root `README.md`). The `data/` directory is a Docker volume, so seeded data persists across container restarts.
