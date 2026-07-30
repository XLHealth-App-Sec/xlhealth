DROP TABLE IF EXISTS clinical_notes;
DROP TABLE IF EXISTS ehr_patients;
DROP TABLE IF EXISTS staff;

CREATE TABLE staff (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    full_name     TEXT NOT NULL,
    role          TEXT NOT NULL CHECK (role IN ('clinician', 'nurse', 'front_desk'))
);

CREATE TABLE ehr_patients (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    mrn        TEXT NOT NULL UNIQUE,
    first_name TEXT NOT NULL,
    last_name  TEXT NOT NULL,
    dob        TEXT NOT NULL,
    phone      TEXT NOT NULL,
    allergies  TEXT
);

CREATE TABLE clinical_notes (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id      INTEGER NOT NULL REFERENCES ehr_patients(id),
    author_staff_id INTEGER NOT NULL REFERENCES staff(id),
    diagnosis       TEXT,
    medication      TEXT,
    note_text       TEXT NOT NULL,
    created_at      TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
