# XLHealth

**XLHealth** is a fictional mid-size healthcare provider network, built as an application security portfolio project. It exists to practice security assessment, asset management and classification, exploitation, and remediation against a small but realistic multi-system environment.

> **Disclaimer:** XLHealth is not a real company. It has no affiliation with any real healthcare provider, payer, or brand. All patients, employees, providers, appointments, claims, and records in every system here are synthetic/fake data generated for training purposes. No real Protected Health Information (PHI) or personal data is used anywhere in this project.

## Organization

XLHealth is organized into four teams:

| Team | Responsibilities |
|---|---|
| Engineering | Builds and operates the five systems below |
| Clinical Ops | Owns patient care workflows: scheduling, provider records, patient portal content |
| Billing | Owns claims submission, insurance verification, and patient invoicing |
| IT / Security | Owns infrastructure, identity, network exposure, and security assessments |

## Environments

XLHealth systems run across three environments:

- **prod** — customer/patient/staff-facing, live data
- **staging** — pre-release validation, mirrors prod configuration
- **internal** — corporate-network-only tooling and services

## Systems

| ID | System | Type | Sensitivity | Exposure |
|---|---|---|---|---|
| XLH-01 | Patient Portal | Web app | Critical (PHI) | External |
| XLH-02 | Provider Dashboard (EHR) | Web app | Critical (PHI, write access) | Internal/VPN |
| XLH-03 | Scheduling API | REST API | High (PHI-adjacent) | External (API) |
| XLH-04 | Billing & Claims Service | Backend service | High (financial + insurance) | Internal |
| XLH-05 | Staff Admin Portal | Internal tool | Medium (employee data) | Internal (but misconfigured to be externally reachable) |

Each system lives in its own top-level directory (`xlh-0X-*`), is independently runnable, and is backed by its own SQLite database seeded with synthetic data. See each app's own `README.md` for setup and run instructions.

## Running everything with Docker

The fastest way to get all five systems up at once:

```bash
docker compose up --build
```

This builds and starts all five apps, each on its own port, each auto-seeding its own SQLite database into a Docker volume on first start (data persists across restarts; delete the volume to reset to a clean seeded state):

| System | URL |
|---|---|
| XLH-01 — Patient Portal | http://localhost:5001 |
| XLH-02 — Provider Dashboard | http://localhost:5002 |
| XLH-03 — Scheduling API | http://localhost:5003 |
| XLH-04 — Billing & Claims Service | http://localhost:5004 |
| XLH-05 — Staff Admin Portal | http://localhost:5005 |

Stop everything with `docker compose down` (add `-v` to also wipe the seeded data volumes and start fresh next time). Each service is also reachable from the others over the compose network by its service name (`patient-portal`, `provider-dashboard`, `scheduling-api`, `billing-service`, `staff-admin-portal`) — useful context for anything involving server-side requests between systems.

Prefer running a single app without Docker? Each app's own `README.md` has plain `python app.py` instructions too.

## Further reading

- [`docs/asset-inventory.md`](docs/asset-inventory.md) — full asset inventory across all five systems
- [`docs/classification-framework.md`](docs/classification-framework.md) — sensitivity tiers and criticality scoring methodology used to classify these assets

## Branches

- `main` — active working branch
- `vulnerable` — frozen snapshot of the initial seeded state of all five systems, kept permanently as a baseline to test and re-test against
