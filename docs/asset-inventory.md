# Asset Inventory

This inventory tracks every system in the XLHealth environment. It is the source of truth for ownership, data sensitivity, exposure, and compliance scope — used to prioritize security assessment and remediation work.

See [`classification-framework.md`](classification-framework.md) for how the Sensitivity Tier and Criticality Score columns are derived.

| System ID | Name | Owner | Environment | Data Types Stored | Sensitivity Tier | Exposure | Compliance Scope | Last Assessed |
|---|---|---|---|---|---|---|---|---|
| XLH-01 | Patient Portal | Clinical Ops / Engineering | prod | Patient demographics, appointment history, secure messages, insurance ID | Critical (PHI) | External (public internet) | HIPAA | TBD |
| XLH-02 | Provider Dashboard (EHR) | Clinical Ops / Engineering | prod | Patient charts, clinical notes, prescriptions, diagnoses | Critical (PHI, write access) | Internal/VPN | HIPAA | TBD |
| XLH-03 | Scheduling API | Engineering | prod, staging | Appointment slots, patient/provider identifiers, visit reason codes | High (PHI-adjacent) | External (API) | HIPAA | TBD |
| XLH-04 | Billing & Claims Service | Billing / Engineering | prod, internal | Insurance claims, payer IDs, billing codes, payment records | High (financial + insurance) | Internal | HIPAA (claims contain PHI) | TBD |
| XLH-05 | Staff Admin Portal | IT / Security | internal | Employee accounts, roles, HR contact info | Medium (employee data) | Internal (misconfigured — externally reachable) | Internal policy only | TBD |

## Notes

- **Last Assessed** is intentionally left blank (`TBD`) for every system — this project's own security review is the first assessment cycle, tracked as it happens rather than backfilled.
- XLH-05's exposure is flagged as a known configuration discrepancy: it is designed and intended to be internal-only, but is currently reachable externally. This is treated in this inventory as a realistic, common real-world misclassification rather than corrected retroactively — the same way asset inventories often drift from actual network reality until an assessment catches it.
- All data listed above is synthetic/fake, generated for this training environment. No real PHI, financial records, or employee data exist in XLHealth.
