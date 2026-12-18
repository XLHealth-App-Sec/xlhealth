# XLH-01 Patient Portal: Application Security Assessment

| | |
|---|---|
| **System** | XLH-01 Patient Portal (`xlh-01-patient-portal/`) |
| **Commit assessed** | `5484ee5` (main) |
| **Assessment type** | STRIDE threat model + manual secure code review |
| **Data classification** | Critical: PHI (demographics, insurance ID, clinical notes, messages) |
| **Exposure** | External, public internet |
| **Compliance scope** | HIPAA |
| **Author** | Emmanuel Rosario |
| **Date** | 2026-12-18 |
| **Report version** | 1.0 |
| **Threat model** | [`docs/threat-models/xlh-01-patient-portal.json`](../threat-models/xlh-01-patient-portal.json) (OWASP Threat Dragon 2.6) |

> XLHealth is a fictional organization built for security training. All data in it is synthetic. No real PHI is involved.

---

## 1. Executive summary

**Overall risk: Critical.** An unauthenticated attacker on the internet can read or change any patient's records today, through at least four independent paths: a forged session, a predictable password-reset token, SQL injection in the public appointment search, and the public search itself returning PHI by surname. A fifth path (IDOR) needs only a free patient account.

**Business impact.** Any of these would be a reportable HIPAA breach covering potentially every patient in the system. With no audit trail, XLHealth could not determine who accessed what, so it would have to assume the worst case and notify everyone.

| Severity | Findings |
|---|---|
| Critical | 5 |
| High | 3 |
| Medium | 8 |
| Low | 1 |
| **Total** | **17** |

**Root causes.** The 17 findings come from five missing controls: secret management, a central authorization layer, safe data access, hardened authentication flows, and security logging (see [Section 5](#5-systemic-issues)).

**Top recommendations.**

1. Fix the five Critical findings within 7 days: rotate the session key, replace the reset-token scheme, parameterize the search query, take the public search offline until it is redesigned, and add ownership checks to appointment access.
2. Put the portal behind TLS and add rate limiting on authentication endpoints within 30 days.
3. Add guardrails in CI (secrets scanning, SAST rules for SQL and secrets, per-route authorization tests) so these classes of bug don't return.

**Decision needed.** XLH-01 should not be exposed to the internet until the Critical findings are fixed and verified.

---

## 2. Scope and method

**In scope:** all routes in `app.py` (registration, login, password reset, dashboard, appointment detail, public search, messaging); session handling; data access to SQLite `xlh01.db`; application logging; Jinja templates; the Dockerfile.

**Out of scope:** hosting infrastructure and network (no deployment config in the repo); XLH-02 to XLH-05; dynamic testing (DAST); third-party dependency review (SCA). These are planned for later cycles.

**Method:**

1. Built a Level 1 data-flow diagram with two trust boundaries: the untrusted internet and patient browser, and the trusted Flask server.
2. Applied STRIDE per element in OWASP Threat Dragon, producing 25 threats.
3. Confirmed each threat in the source code.
4. Merged threats that share a root cause into 17 findings.

### Severity rating

Severity is likelihood × impact. It is raised one level when PHI is exposed to an unauthenticated attacker. CVSS 3.1 base scores are recorded for reference; where context makes the risk higher than CVSS suggests, the finding explains why.

| Likelihood ↓ / Impact → | Low | Medium | High |
|---|---|---|---|
| **High** (unauthenticated, trivial) | Medium | High | Critical |
| **Medium** (needs an account or some skill) | Low | Medium | High |
| **Low** (needs insider access or a rare condition) | Low | Low | Medium |

| Severity | Fix within |
|---|---|
| Critical | 7 days |
| High | 30 days |
| Medium | 90 days |
| Low | Next planned release |

### Data-flow diagram (summary)

```
 UNTRUSTED (internet + browser)      ┆   TRUSTED: XLH-01 Flask server
                                     ┆
 [Patient] ──credentials ⇄ cookie──▶ ┆ ─▶ (Auth flow) ──▶ [Application logs]
     │                               ┆         │
     ▼                               ┆         ▼
 [Session cookie] ──cookie+request─▶ ┆ ─▶ (Patient views) ──▶ [SQLite xlh01.db (PHI)]
                                     ┆                              ▲
 [Anonymous visitor] ──?last_name=─▶ ┆ ─▶ (Public lookup) ──────────┘
```

---

## 3. Findings summary

| ID | Finding | STRIDE | Severity | CVSS 3.1 |
|---|---|---|---|---|
| [XLH01-001](#xlh01-001-hardcoded-session-signing-key) | Hardcoded session signing key | S, T | Critical | 9.1 |
| [XLH01-002](#xlh01-002-predictable-password-reset-token) | Predictable password-reset token | S | Critical | 9.1 |
| [XLH01-003](#xlh01-003-sql-injection-in-public-appointment-search) | SQL injection in public appointment search | T, I | Critical | 7.5 |
| [XLH01-004](#xlh01-004-public-lookup-exposes-phi-by-last-name) | Public lookup exposes PHI by last name | I | Critical | 7.5 |
| [XLH01-005](#xlh01-005-idor-on-appointment-detail) | IDOR on appointment detail | I, E | Critical | 6.5 |
| [XLH01-006](#xlh01-006-no-transport-encryption) | No transport encryption | I, T | High | 6.8 |
| [XLH01-007](#xlh01-007-secrets-and-phi-leak-into-logs-and-urls) | Secrets and PHI leak into logs and URLs | I | High | 6.5 |
| [XLH01-008](#xlh01-008-no-brute-force-protection-on-login) | No brute-force protection on login | S | High | 7.4 |
| [XLH01-009](#xlh01-009-sessions-never-expire-and-cannot-be-revoked) | Sessions never expire and cannot be revoked | S | Medium | 6.8 |
| [XLH01-010](#xlh01-010-no-csrf-protection) | No CSRF protection | T | Medium | 4.3 |
| [XLH01-011](#xlh01-011-account-enumeration-on-registration) | Account enumeration on registration | I | Medium | 5.3 |
| [XLH01-012](#xlh01-012-no-tamper-proof-security-audit-trail) | No tamper-proof security audit trail | R, T | Medium | 4.3 |
| [XLH01-013](#xlh01-013-no-rate-limiting-on-auth-and-lookup-endpoints) | No rate limiting on auth and lookup endpoints | D | Medium | 5.3 |
| [XLH01-014](#xlh01-014-phi-unencrypted-at-rest) | PHI unencrypted at rest | I | Medium | 4.4 |
| [XLH01-015](#xlh01-015-container-runs-as-root-with-no-database-privilege-separation) | Container runs as root, no DB privilege separation | T, E | Medium | 5.0 |
| [XLH01-016](#xlh01-016-no-backups-of-patient-data) | No backups of patient data | D | Medium | 4.4 |
| [XLH01-017](#xlh01-017-message-endpoint-can-be-spammed) | Message endpoint can be spammed | D | Low | 4.3 |

---

## 4. Detailed findings

### XLH01-001: Hardcoded session signing key

| | |
|---|---|
| **Severity** | Critical: `CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:N` (9.1) |
| **STRIDE** | Spoofing, Tampering |
| **CWE** | CWE-321: Use of Hard-coded Cryptographic Key |
| **OWASP Top 10 (2021)** | A02 Cryptographic Failures; A07 Identification and Authentication Failures |
| **Location** | `app.py:14` |

**Description.** Flask stores the session in a client-side cookie signed with `app.secret_key`. The key is a fixed string committed to a public repository, so anyone can sign their own session cookies.

**Attack scenario.** An unauthenticated attacker signs a cookie containing another patient's `patient_id`. The app accepts it and treats the attacker as that patient.

**Impact.** Full read access to any patient's demographics, appointments and messages, and the ability to send messages as them. The key stays in git history, so a code change alone does not close the risk.

**Root cause.** No secret management. Configuration lives in code, with no separation between development and production.

**Recommendation.**

```python
app.secret_key = os.environ["FLASK_SECRET_KEY"]   # fail fast if missing
app.config.update(
    SESSION_COOKIE_SECURE=True,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
)
```

Generate the key with `secrets.token_hex(32)` and store it in a secret manager. Treat the old key as compromised and rotate it, which logs every patient out once.

**Verification.** A cookie signed with the old key redirects to `/login`. The app refuses to start without `FLASK_SECRET_KEY`. Gitleaks and a Semgrep rule flagging string literals assigned to `secret_key` run in CI.

---

### XLH01-002: Predictable password-reset token

| | |
|---|---|
| **Severity** | Critical: `CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:N` (9.1) |
| **STRIDE** | Spoofing |
| **CWE** | CWE-640: Weak Password Recovery Mechanism for Forgotten Password; CWE-330: Use of Insufficiently Random Values |
| **OWASP Top 10 (2021)** | A07 Identification and Authentication Failures |
| **Location** | `app.py:47` (`make_reset_token`), `app.py:188-230` |

**Description.** The reset token is `md5(email)`. The email address is not secret, so anyone can compute any patient's token. Tokens also never expire and are stored in plaintext.

**Attack scenario.** An attacker who knows a patient's email requests a reset, computes the token offline and sets a new password.

**Impact.** Account takeover of any patient whose email is known or guessable, combined with XLH01-011 (enumeration).

**Root cause.** The token is derived from public data instead of being random. Replacing MD5 with SHA-256 would not fix it.

**Recommendation.** Generate tokens with `secrets.token_urlsafe(32)`. Store only a SHA-256 hash, expire after 15 minutes, invalidate after one use and after any successful login, and rate-limit reset requests per account and IP.

**Verification.** Unit tests: two resets for the same email produce different tokens; an expired or reused token is rejected; the database contains no raw tokens.

---

### XLH01-003: SQL injection in public appointment search

| | |
|---|---|
| **Severity** | Critical: `CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N` (7.5) |
| **STRIDE** | Tampering, Information disclosure |
| **CWE** | CWE-89: SQL Injection |
| **OWASP Top 10 (2021)** | A03 Injection |
| **Location** | `app.py:166` |

**Description.** `/appointments/search` builds its query with an f-string: `WHERE pt.last_name = '{last_name}'`. No authentication is required.

**Attack scenario.** An attacker appends a `UNION SELECT` to read any table. Python's `sqlite3` runs one statement per call, which blocks stacked writes, so the impact is full read access.

**Impact.** Disclosure of the whole database: every patient's demographics, insurance IDs, password hashes, active reset tokens and clinical notes. CVSS rates this 7.5 (High). It is rated Critical here because it is unauthenticated, trivial and exposes PHI in bulk.

**Root cause.** String-built SQL. There is no safe data-access pattern enforced by tooling.

**Recommendation.**

```python
db.execute("... WHERE pt.last_name = ?", (last_name,))
```

Add a Semgrep rule in CI that blocks f-strings, `%` and `.format()` inside `execute()`.

**Verification.** A payload containing a single quote returns no results and no error. The Semgrep rule fails the build on a test file that reintroduces the pattern.

---

### XLH01-004: Public lookup exposes PHI by last name

| | |
|---|---|
| **Severity** | Critical: `CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N` (7.5) |
| **STRIDE** | Information disclosure |
| **CWE** | CWE-359: Exposure of Private Personal Information to an Unauthorized Actor |
| **OWASP Top 10 (2021)** | A04 Insecure Design |
| **Location** | `app.py:151-170`, `templates/search_results.html` |

**Description.** The endpoint lets visitors confirm a visit without an account, but a surname is not a secret. Any visitor who enters a common last name sees full names, dates, providers, visit reasons and status for every matching patient. **This remains after XLH01-003 is fixed.**

**Impact.** Unauthenticated bulk disclosure of PHI. Visit reasons can reveal diagnoses.

**Root cause.** A design decision traded security for convenience without a threat model.

**Recommendation.** Take the endpoint offline until it is redesigned. If the feature is needed, require proof of identity (last name + date of birth + a one-time code sent by SMS or email) and return only "You have an appointment on <date>", with no reason or provider. Add rate limiting and audit logging.

**Verification.** Design review sign-off. An integration test confirms the endpoint returns no PHI without a valid one-time code.

---

### XLH01-005: IDOR on appointment detail

| | |
|---|---|
| **Severity** | Critical: `CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:N/A:N` (6.5) |
| **STRIDE** | Information disclosure (horizontal elevation of privilege) |
| **CWE** | CWE-639: Authorization Bypass Through User-Controlled Key |
| **OWASP Top 10 (2021)** | A01 Broken Access Control |
| **Location** | `app.py:133-149` |

**Description.** `/appointments/<id>` queries `WHERE a.id = ?` with no check that the appointment belongs to the logged-in patient. IDs are sequential.

**Attack scenario.** A patient registers a free account and increments the ID to read every appointment, including visit notes.

**Impact.** Bulk disclosure of clinical notes. CVSS rates this 6.5 because it requires a login (PR:L), but registration is open to anyone, so the barrier is effectively zero. It is rated Critical here.

**Root cause.** No central authorization layer. Each route is responsible for its own checks, and this one has none.

**Recommendation.**

```python
"... WHERE a.id = ? AND a.patient_id = ?", (appt_id, session["patient_id"])
```

Return 404 (not 403) when nothing matches, so the response doesn't confirm the record exists. Move ownership checks into a shared data-access function used by every route.

**Verification.** An integration test where patient A requests patient B's appointment gets 404. Add an equivalent test for every route that takes an object ID.

---

### XLH01-006: No transport encryption

| | |
|---|---|
| **Severity** | High: `CVSS:3.1/AV:A/AC:H/PR:N/UI:N/S:U/C:H/I:H/A:N` (6.8) |
| **STRIDE** | Information disclosure, Tampering |
| **CWE** | CWE-319: Cleartext Transmission of Sensitive Information; CWE-614: Sensitive Cookie Without 'Secure' Attribute |
| **OWASP Top 10 (2021)** | A02 Cryptographic Failures |
| **Location** | `app.py:240` (`app.run`), session cookie configuration |

**Description.** The app serves plain HTTP with no HSTS, and the session cookie has no `Secure` flag.

**Attack scenario.** Anyone on the network path (public Wi-Fi, a compromised router) reads passwords at login, captures session cookies, and can modify pages in transit to inject a fake login form or script.

**Impact.** Credential and session theft and PHI disclosure. HIPAA's transmission-security standard expects encryption for PHI in transit.

**Recommendation.** Terminate TLS 1.2+ at a reverse proxy, redirect HTTP to HTTPS, send `Strict-Transport-Security`, set `SESSION_COOKIE_SECURE=True`, and replace the Flask development server with a production WSGI server (gunicorn).

**Verification.** Requests to `http://` return a redirect. The response carries an HSTS header. The cookie shows `Secure; HttpOnly; SameSite=Lax`.

---

### XLH01-007: Secrets and PHI leak into logs and URLs

| | |
|---|---|
| **Severity** | High: `CVSS:3.1/AV:N/AC:L/PR:H/UI:N/S:U/C:H/I:H/A:N` (6.5) |
| **STRIDE** | Information disclosure |
| **CWE** | CWE-532: Insertion of Sensitive Information into Log File; CWE-598: Use of GET Request Method With Sensitive Query Strings |
| **OWASP Top 10 (2021)** | A09 Security Logging and Monitoring Failures |
| **Location** | `app.py:205`; reset link and search use GET query strings |

**Description.** `forgot_password()` logs the full reset link, email and token included. The token and email also travel in the reset URL's query string, and searched surnames travel in `?last_name=`. Werkzeug's access log records full URLs, as do browser history, proxies and the `Referer` header.

**Impact.** Anyone with log access (ops staff, a log aggregator, backups, an attacker on the server) can take over any account that has an open reset. It is High rather than Critical because log access is required (PR:H). CVSS rates it 6.5 (Medium); it is rated High here because log access is typically shared widely (ops staff, aggregators, backups) and every open reset is a full account takeover.

**Root cause.** No logging policy defining what must never be logged.

**Recommendation.** Never log secrets or tokens. Send reset links through the email service only. Redact query strings and PII in the access-log format. Submit reset tokens and search terms with POST instead of in the URL. Restrict log access and set retention.

**Verification.** A log review after a full reset flow finds no token or email. A unit test asserts the logger is never called with token values.

---

### XLH01-008: No brute-force protection on login

| | |
|---|---|
| **Severity** | High: `CVSS:3.1/AV:N/AC:H/PR:N/UI:N/S:U/C:H/I:H/A:N` (7.4) |
| **STRIDE** | Spoofing |
| **CWE** | CWE-307: Improper Restriction of Excessive Authentication Attempts; CWE-521: Weak Password Requirements |
| **OWASP Top 10 (2021)** | A07 Identification and Authentication Failures |
| **Location** | `app.py:88-102`, `app.py:56-86` |

**Description.** `/login` allows unlimited attempts with no lockout, delay, CAPTCHA or MFA. Registration has no password policy.

**Attack scenario.** Brute-force one account, or spray common passwords (`Password123!`) across many accounts found via XLH01-011.

**Recommendation.** Rate-limit per IP and per account (e.g. Flask-Limiter), add progressive delays, check new passwords against breached-password lists, and offer MFA. Use temporary rather than permanent lockout, so attackers cannot lock real patients out.

**Verification.** The 11th failed attempt within a minute returns 429. Registration rejects passwords found in a breached-password list.

---

### XLH01-009: Sessions never expire and cannot be revoked

| | |
|---|---|
| **Severity** | Medium: `CVSS:3.1/AV:N/AC:H/PR:N/UI:R/S:U/C:H/I:H/A:N` (6.8) |
| **STRIDE** | Spoofing |
| **CWE** | CWE-613: Insufficient Session Expiration |
| **OWASP Top 10 (2021)** | A07 Identification and Authentication Failures |
| **Location** | `app.py:104-108` (`/logout`), session configuration |

**Description.** The session is a stateless signed cookie. `/logout` only clears the browser's copy, so a stolen cookie keeps working indefinitely, even after logout or a password change. The session is not regenerated at login.

**Recommendation.** Use server-side sessions (Redis or the database) so logout and password changes destroy them. Set an idle timeout (15 minutes for PHI) and an absolute lifetime, and regenerate the session at login.

**Verification.** A cookie captured before logout is rejected after logout.

---

### XLH01-010: No CSRF protection

| | |
|---|---|
| **Severity** | Medium: `CVSS:3.1/AV:N/AC:L/PR:N/UI:R/S:U/C:N/I:L/A:N` (4.3) |
| **STRIDE** | Tampering |
| **CWE** | CWE-352: Cross-Site Request Forgery |
| **OWASP Top 10 (2021)** | A01 Broken Access Control |
| **Location** | `app.py:172-186` (`/messages/new`) and all POST forms |

**Description.** State-changing forms have no CSRF token, and `SameSite` is not set explicitly.

**Attack scenario.** A logged-in patient visits a malicious page that auto-submits a form, sending a message to their care team with attacker-chosen content (false symptoms, medication requests).

**Recommendation.** Enable Flask-WTF `CSRFProtect`, add `{{ csrf_token() }}` to every form, and set `SESSION_COOKIE_SAMESITE="Lax"`.

**Verification.** A cross-origin POST without a token returns 400.

---

### XLH01-011: Account enumeration on registration

| | |
|---|---|
| **Severity** | Medium: `CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N` (5.3) |
| **STRIDE** | Information disclosure |
| **CWE** | CWE-204: Observable Response Discrepancy |
| **OWASP Top 10 (2021)** | A07 Identification and Authentication Failures |
| **Location** | `app.py:72` |

**Description.** `/register` responds "An account with that email already exists." Login and forgot-password already use generic messages; registration does not.

**Impact.** Confirms that a person is an XLHealth patient, which is sensitive in itself, and builds target lists for XLH01-002 and XLH01-008.

**Recommendation.** Return the same response either way ("Check your email to continue") and send the actual outcome by email. Rate-limit registration.

**Verification.** Registering an existing and a new email produces identical responses.

---

### XLH01-012: No tamper-proof security audit trail

| | |
|---|---|
| **Severity** | Medium: `CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:U/C:N/I:L/A:N` (4.3) |
| **STRIDE** | Repudiation, Tampering |
| **CWE** | CWE-778: Insufficient Logging |
| **OWASP Top 10 (2021)** | A09 Security Logging and Monitoring Failures |
| **Location** | Application-wide |

**Description.** The app records no security events: logins, failed logins, resets, record views, messages and anonymous lookups all go unrecorded. The logs that do exist stay on the app server, where anyone who compromises it can edit them.

**Impact.** Patients can deny actions, and after any finding above is exploited, XLHealth cannot determine what was accessed. HIPAA's Security Rule requires audit controls for systems holding PHI (§164.312(b)). CVSS does not capture this well, because it measures attacker gain rather than defender loss.

**Recommendation.** Emit structured audit events (patient ID, action, target record, timestamp, IP, result). Ship them off the host immediately to append-only storage (e.g. S3 Object Lock or a SIEM with immutability), hash-chain the entries, and alert when logging stops.

**Verification.** Each audited action produces exactly one event in the external store. The app's credentials cannot delete events.

---

### XLH01-013: No rate limiting on auth and lookup endpoints

| | |
|---|---|
| **Severity** | Medium: `CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:N/A:L` (5.3) |
| **STRIDE** | Denial of service |
| **CWE** | CWE-770: Allocation of Resources Without Limits or Throttling |
| **OWASP Top 10 (2021)** | A04 Insecure Design |
| **Location** | `/login`, `/register`, `/forgot-password`, `/appointments/search` |

**Description.** Password hashing is deliberately CPU-heavy. With no throttling, floods of login or registration requests slow the portal for real patients, and the public search can be scripted to harvest data and to run expensive queries.

**Recommendation.** Rate limits per IP and per account at the app and at the reverse proxy or WAF, a cap on search results, and query timeouts.

**Verification.** A load test from one source receives 429 responses before latency degrades for other users.

---

### XLH01-014: PHI unencrypted at rest

| | |
|---|---|
| **Severity** | Medium: `CVSS:3.1/AV:L/AC:L/PR:H/UI:N/S:U/C:H/I:N/A:N` (4.4) |
| **STRIDE** | Information disclosure |
| **CWE** | CWE-311: Missing Encryption of Sensitive Data |
| **OWASP Top 10 (2021)** | A02 Cryptographic Failures |
| **Location** | `data/xlh01.db` on the Docker volume |

**Description.** The database is a plain SQLite file. Anyone with access to the host disk, the volume, a backup or a snapshot can copy all PHI. Properly encrypted data that is lost usually does not trigger HIPAA breach notification, so this directly affects breach liability.

**Recommendation.** Encrypt the volume or disk (LUKS or managed-disk encryption) and the backups, restrict file permissions to the app user, and consider field-level encryption for `insurance_id` and `clinical_note`.

**Verification.** Infrastructure review confirms encryption on the volume and backups.

---

### XLH01-015: Container runs as root with no database privilege separation

| | |
|---|---|
| **Severity** | Medium: `CVSS:3.1/AV:N/AC:H/PR:H/UI:N/S:U/C:N/I:H/A:L` (5.0) |
| **STRIDE** | Tampering, Elevation of privilege |
| **CWE** | CWE-250: Execution with Unnecessary Privileges |
| **OWASP Top 10 (2021)** | A05 Security Misconfiguration |
| **Location** | `Dockerfile` (no `USER` instruction) |

**Description.** The container runs as root, and SQLite has no database roles. Any code execution in the app, through a bug or a compromised dependency, has unrestricted read, write and delete over all data and the container filesystem.

**Recommendation.** Add a non-root `USER` to the Dockerfile, run with a read-only root filesystem where only the data volume is writable, and drop Linux capabilities. For production, move to PostgreSQL with separate least-privilege roles.

**Verification.** `docker exec <container> id` shows a non-root UID. Writes outside the data volume fail.

---

### XLH01-016: No backups of patient data

| | |
|---|---|
| **Severity** | Medium: `CVSS:3.1/AV:L/AC:L/PR:H/UI:N/S:U/C:N/I:N/A:H` (4.4) |
| **STRIDE** | Denial of service |
| **CWE** | n/a (operational control) |
| **Location** | Deployment (`docker-compose.yml` volume) |

**Description.** The database lives on a single Docker volume with no backup. Deleting the volume, ransomware or file corruption means permanent loss of patient data. HIPAA's contingency-plan standard requires a data backup plan.

**Recommendation.** Schedule encrypted backups to separate storage, test restores regularly, and enable SQLite WAL mode.

**Verification.** A documented restore test recovers the database to a known point in time.

---

### XLH01-017: Message endpoint can be spammed

| | |
|---|---|
| **Severity** | Low: `CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:U/C:N/I:N/A:L` (4.3) |
| **STRIDE** | Denial of service |
| **CWE** | CWE-770: Allocation of Resources Without Limits or Throttling |
| **Location** | `app.py:172-186` |

**Description.** Message subject and body have no length limit and no rate limit. One account can fill the database and bury care-team inboxes.

**Recommendation.** Cap field lengths, set Flask's `MAX_CONTENT_LENGTH`, and limit messages per patient per hour.

**Verification.** An oversized message returns 413. The sixth message within an hour returns 429.

---

## 5. Systemic issues

The findings cluster around five missing controls. Fixing the control closes today's findings and prevents the next ones.

| Missing control | Findings | Systemic fix |
|---|---|---|
| Secret management | 001 | Secrets come from a vault or environment, never code. Gitleaks and Semgrep secret rules run in CI. |
| Central authorization | 004, 005 | One data-access layer enforces ownership, deny by default. Every route that takes an object ID gets an authorization test. |
| Safe data access | 003 | Parameterized queries only, enforced by a SAST rule that fails the build. |
| Hardened authentication flows | 002, 008, 009, 010, 011 | Use a vetted library or identity provider for sessions, reset, MFA and CSRF instead of hand-rolled code. |
| Security logging and transport | 006, 007, 012, 013 | A logging policy (what to log, what never to log), immutable audit storage, TLS everywhere, and a rate-limiting standard. |

Deployment hygiene (014, 015, 016) should be addressed through a hardened container baseline and an infrastructure review.

---

## 6. Remediation roadmap

**Within 7 days: stop the exposure**

- [ ] XLH01-001: move the key to the environment and rotate it
- [ ] XLH01-002: random, hashed, expiring, single-use reset tokens
- [ ] XLH01-003: parameterize the search query
- [ ] XLH01-004: take the public search offline pending redesign
- [ ] XLH01-005: ownership check on appointment access

**Within 30 days: fix the High findings and the root causes**

- [ ] XLH01-006: TLS, HSTS, Secure cookies, production WSGI server
- [ ] XLH01-007: remove secrets from logs and URLs
- [ ] XLH01-008: rate limiting, password policy, MFA option
- [ ] Central authorization layer and audit-event pipeline

**Within 90 days: Medium findings and regression prevention**

- [ ] XLH01-009 to XLH01-016
- [ ] CI pipeline: Gitleaks, Semgrep, dependency scanning (pip-audit or OSV-Scanner), ZAP baseline against staging
- [ ] A security regression test for every finding
- [ ] Threat model review on any change that crosses a trust boundary

**Next release:** XLH01-017.

---

## 7. Positive observations

- Passwords are hashed with Werkzeug's salted password hashing, not stored in plaintext or with a fast hash.
- All queries except the public search use parameterized statements.
- Login and forgot-password return generic messages that don't reveal whether an account exists.
- Jinja autoescaping is enabled and no template uses `|safe`. XSS was checked and is not exploitable in the current templates.
- `*.db` files are git-ignored, so no database is committed to the repository.

---

## 8. References

- [OWASP Application Security Verification Standard (ASVS)](https://owasp.org/www-project-application-security-verification-standard/)
- [OWASP Top 10](https://owasp.org/www-project-top-ten/)
- [OWASP Cheat Sheet Series](https://cheatsheetseries.owasp.org/)
- [MITRE CWE](https://cwe.mitre.org/)
- [OWASP Threat Dragon](https://owasp.org/www-project-threat-dragon/)
- [CVSS v3.1 Specification](https://www.first.org/cvss/v3.1/specification-document)