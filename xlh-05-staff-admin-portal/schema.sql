DROP TABLE IF EXISTS employees;

CREATE TABLE employees (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    full_name     TEXT NOT NULL,
    department    TEXT NOT NULL,
    job_title     TEXT NOT NULL,
    ssn           TEXT NOT NULL,
    salary        REAL NOT NULL,
    is_active     INTEGER NOT NULL DEFAULT 1
);
