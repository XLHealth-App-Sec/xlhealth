DROP TABLE IF EXISTS appointments;
DROP TABLE IF EXISTS patient_tokens;
DROP TABLE IF EXISTS sched_patients;
DROP TABLE IF EXISTS providers;

CREATE TABLE providers (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    name      TEXT NOT NULL,
    specialty TEXT NOT NULL
);

CREATE TABLE sched_patients (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    first_name TEXT NOT NULL,
    last_name  TEXT NOT NULL,
    phone      TEXT NOT NULL,
    email      TEXT NOT NULL
);

-- Access tokens issued to patients after they authenticate through the
-- Patient Portal; the portal calls this API on the patient's behalf using
-- the token as a bearer credential.
CREATE TABLE patient_tokens (
    token      TEXT PRIMARY KEY,
    patient_id INTEGER NOT NULL REFERENCES sched_patients(id)
);

CREATE TABLE appointments (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id INTEGER NOT NULL REFERENCES sched_patients(id),
    provider_id INTEGER NOT NULL REFERENCES providers(id),
    slot_time  TEXT NOT NULL,
    reason     TEXT NOT NULL,
    status     TEXT NOT NULL DEFAULT 'booked'
);
