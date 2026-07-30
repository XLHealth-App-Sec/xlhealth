DROP TABLE IF EXISTS claims;
DROP TABLE IF EXISTS payers;

CREATE TABLE payers (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    name             TEXT NOT NULL,
    verification_url TEXT NOT NULL
);

CREATE TABLE claims (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_name   TEXT NOT NULL,
    patient_ssn    TEXT NOT NULL,
    insurance_id   TEXT NOT NULL,
    payer_id       INTEGER NOT NULL REFERENCES payers(id),
    procedure_code TEXT NOT NULL,
    amount         REAL NOT NULL,
    status         TEXT NOT NULL DEFAULT 'submitted',
    created_at     TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
