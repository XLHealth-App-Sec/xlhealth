# Asset Classification Framework

This document defines how XLHealth systems are classified for sensitivity and criticality, so that classification is applied consistently across the asset inventory rather than assigned ad hoc per system.

## Sensitivity tiers

Every system is assigned exactly one sensitivity tier, based on the most sensitive data type it stores or processes:

| Tier | Definition | Examples |
|---|---|---|
| **Public** | Data intended for public consumption; disclosure causes no harm | Marketing pages, public provider directory listings |
| **Internal** | Non-sensitive operational data; disclosure is a minor policy violation but not a compliance or safety issue | Internal wikis, non-PII operational metrics |
| **Confidential** | Data that causes real harm if disclosed — financial loss, competitive harm, privacy violation — but is not health information | Employee HR records, billing/payment data, insurance payer identifiers |
| **Critical-PHI** | Protected Health Information as defined by HIPAA, or data that grants write access to PHI | Patient demographics, clinical notes, diagnoses, prescriptions, appointment history tied to an identifiable patient |

A system that stores data spanning multiple tiers is classified at its **highest** applicable tier.

## Criticality scoring

Criticality is a simple product of three factors, each scored 1–3:

```
Criticality Score = Sensitivity (1-3) × Exposure (1-3) × Business Impact (1-3)
```

**Sensitivity** (maps from the tier above):
| Score | Tier |
|---|---|
| 1 | Public / Internal |
| 2 | Confidential |
| 3 | Critical-PHI |

**Exposure** — how reachable the system is to an attacker:
| Score | Exposure |
|---|---|
| 1 | Internal only, network-segmented, no external path |
| 2 | Internal, but reachable via VPN or from a broader internal network |
| 3 | Externally reachable (public internet), whether by design or misconfiguration |

**Business Impact** — consequence of a compromise, independent of data sensitivity:
| Score | Impact |
|---|---|
| 1 | Localized inconvenience; no regulatory, safety, or continuity impact |
| 2 | Service disruption, moderate financial loss, or partial compliance exposure |
| 3 | Patient safety impact, major regulatory/legal exposure (e.g. HIPAA breach notification), or network-wide compromise potential |

## Resulting score bands

| Score range | Priority band |
|---|---|
| 1–6 | Low |
| 7–14 | Medium |
| 15–20 | High |
| 21–27 | Critical |

Systems in the Critical band should be assessed first and remediated on the shortest timeline. Scores should be recalculated whenever a system's data types, network placement, or exposure changes — including when exposure turns out to differ from what was originally intended (see the asset inventory's notes on XLH-05).
