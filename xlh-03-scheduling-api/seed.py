"""Seeds xlh03.db with synthetic providers, patients, tokens, and appointments.

All data below is fictional/synthetic, generated for training purposes only.
"""
import os
import random
import sqlite3
from datetime import datetime, timedelta

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "xlh03.db")
SCHEMA_PATH = os.path.join(BASE_DIR, "schema.sql")

FIRST_NAMES = ["Maria", "James", "Linda", "Robert", "Patricia", "Michael",
               "Jennifer", "David", "Susan", "Carlos"]
LAST_NAMES = ["Alvarez", "Chen", "Okafor", "Nguyen", "Smith", "Johnson",
              "Patel", "Garcia", "Kowalski", "Osei"]
SPECIALTIES = ["Family Medicine", "Cardiology", "Dermatology", "Pediatrics", "Orthopedics"]
REASONS = ["Annual physical", "Follow-up visit", "New patient consult",
           "Vaccination", "Sports physical"]


def seed():
    random.seed(11)
    os.makedirs(DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    with open(SCHEMA_PATH) as f:
        conn.executescript(f.read())

    provider_ids = []
    for specialty in SPECIALTIES:
        name = f"Dr. {random.choice(LAST_NAMES)}"
        cur = conn.execute(
            "INSERT INTO providers (name, specialty) VALUES (?, ?)", (name, specialty)
        )
        provider_ids.append(cur.lastrowid)

    patient_ids = []
    for i in range(10):
        first = random.choice(FIRST_NAMES)
        last = random.choice(LAST_NAMES)
        phone = f"555-03{random.randint(10,99)}"
        email = f"{first.lower()}.{last.lower()}{i}@example-mail.test"
        cur = conn.execute(
            "INSERT INTO sched_patients (first_name, last_name, phone, email) VALUES (?, ?, ?, ?)",
            (first, last, phone, email),
        )
        patient_ids.append(cur.lastrowid)
        # Tokens are issued sequentially as patients authenticate.
        token = f"tok-{1000 + i}"
        conn.execute(
            "INSERT INTO patient_tokens (token, patient_id) VALUES (?, ?)",
            (token, cur.lastrowid),
        )

    today = datetime.now()
    for i in range(20):
        patient_id = random.choice(patient_ids)
        provider_id = random.choice(provider_ids)
        slot = (today + timedelta(days=random.randint(-10, 30))).strftime("%Y-%m-%d %H:%M")
        status = "completed" if slot < today.strftime("%Y-%m-%d %H:%M") else "booked"
        conn.execute(
            """INSERT INTO appointments (patient_id, provider_id, slot_time, reason, status)
               VALUES (?, ?, ?, ?, ?)""",
            (patient_id, provider_id, slot, random.choice(REASONS), status),
        )

    conn.commit()
    conn.close()
    print(f"Seeded {DB_PATH}: {len(provider_ids)} providers, {len(patient_ids)} patients "
          f"(with tokens tok-1000..tok-{1000+len(patient_ids)-1}), 20 appointments.")


if __name__ == "__main__":
    seed()
