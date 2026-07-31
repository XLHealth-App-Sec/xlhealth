"""Seeds xlh01.db with synthetic patients, providers, appointments, and messages.

All data below is fictional/synthetic, generated for training purposes only.
"""
import os
import random
import sqlite3
from datetime import datetime, timedelta

from werkzeug.security import generate_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "xlh01.db")
SCHEMA_PATH = os.path.join(BASE_DIR, "schema.sql")

FIRST_NAMES = [
    "Maria", "James", "Linda", "Robert", "Patricia", "Michael", "Jennifer",
    "David", "Susan", "Carlos", "Aisha", "Wei", "Priya", "Tom", "Nina",
]
LAST_NAMES = [
    "Alvarez", "Chen", "Okafor", "Nguyen", "Smith", "Johnson", "Patel",
    "Garcia", "Kowalski", "Osei", "Rossi", "Kim", "Dubois", "Haddad", "Lee",
]
SPECIALTIES = ["Family Medicine", "Cardiology", "Dermatology", "Pediatrics", "Orthopedics"]
REASONS = [
    "Annual physical", "Follow-up: blood pressure", "Persistent cough",
    "Skin rash evaluation", "Sports injury follow-up", "Diabetes management check-in",
    "Vaccination", "Post-surgical follow-up",
]
NOTES = [
    "Vitals stable. Continue current medication.",
    "Patient reports improvement. Recheck in 3 months.",
    "Recommended lab work prior to next visit.",
    "No acute concerns noted during visit.",
]


def seed():
    random.seed(42)
    os.makedirs(DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    with open(SCHEMA_PATH) as f:
        conn.executescript(f.read())

    providers = []
    for i, specialty in enumerate(SPECIALTIES):
        name = f"Dr. {random.choice(LAST_NAMES)}"
        cur = conn.execute(
            "INSERT INTO providers (name, specialty) VALUES (?, ?)", (name, specialty)
        )
        providers.append(cur.lastrowid)

    patients = []
    used_emails = set()
    for i in range(15):
        first = random.choice(FIRST_NAMES)
        last = random.choice(LAST_NAMES)
        email = f"{first.lower()}.{last.lower()}{i}@example-mail.test"
        used_emails.add(email)
        dob = f"19{random.randint(50, 99)}-{random.randint(1,12):02d}-{random.randint(1,28):02d}"
        phone = f"555-01{random.randint(10,99)}"
        insurance_id = f"XLH-INS-{100000 + i}"
        # Every seeded patient uses the same demo password so the training
        # environment is easy to log into: Password123!
        password_hash = generate_password_hash("Password123!")
        cur = conn.execute(
            """INSERT INTO patients
               (first_name, last_name, dob, email, phone, insurance_id, password_hash)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (first, last, dob, email, phone, insurance_id, password_hash),
        )
        patients.append(cur.lastrowid)

    today = datetime.now()
    for i in range(35):
        patient_id = random.choice(patients)
        provider_id = random.choice(providers)
        offset_days = random.randint(-60, 30)
        appt_date = (today + timedelta(days=offset_days)).strftime("%Y-%m-%d %H:%M")
        status = "completed" if offset_days < 0 else "scheduled"
        note = random.choice(NOTES) if status == "completed" else None
        conn.execute(
            """INSERT INTO appointments
               (patient_id, provider_id, appointment_date, reason, status, clinical_note)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (patient_id, provider_id, appt_date, random.choice(REASONS), status, note),
        )

    message_bodies = [
        ("Question about my prescription", "Hi, can I get a refill on my medication before my next visit?"),
        ("Rescheduling request", "I need to move my upcoming appointment to a later date if possible."),
        ("Test results", "Have my recent lab results come back yet?"),
    ]
    for i in range(10):
        patient_id = random.choice(patients)
        subject, body = random.choice(message_bodies)
        conn.execute(
            """INSERT INTO messages (patient_id, subject, body, from_patient)
               VALUES (?, ?, ?, 1)""",
            (patient_id, subject, body),
        )

    conn.commit()
    conn.close()
    print(f"Seeded {DB_PATH}: {len(providers)} providers, {len(patients)} patients, "
          f"35 appointments, 10 messages.")


if __name__ == "__main__":
    seed()
