"""Seeds xlh02.db with synthetic staff, EHR patients, and clinical notes.

All data below is fictional/synthetic, generated for training purposes only.
"""
import os
import random
import sqlite3
from datetime import datetime, timedelta

from werkzeug.security import generate_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "xlh02.db")
SCHEMA_PATH = os.path.join(BASE_DIR, "schema.sql")

FIRST_NAMES = ["Maria", "James", "Linda", "Robert", "Patricia", "Michael",
               "Jennifer", "David", "Susan", "Carlos", "Aisha", "Wei", "Priya"]
LAST_NAMES = ["Alvarez", "Chen", "Okafor", "Nguyen", "Smith", "Johnson",
              "Patel", "Garcia", "Kowalski", "Osei", "Rossi", "Kim"]
ALLERGIES = [None, "Penicillin", "Latex", "None known", "Sulfa drugs", "Peanuts"]
DIAGNOSES = ["Hypertension", "Type 2 diabetes", "Seasonal allergies", "Anxiety",
             "Asthma", "Osteoarthritis"]
MEDS = ["Lisinopril 10mg", "Metformin 500mg", "Albuterol inhaler",
        "Sertraline 50mg", "None prescribed"]
NOTE_TEXT = [
    "Patient presents stable. Continue current care plan.",
    "Discussed lifestyle modifications. Follow-up in 6 weeks.",
    "Reviewed recent labs with patient, results within normal range.",
    "Adjusted medication dosage per patient tolerance.",
]

STAFF_SEED = [
    ("dr.chen", "clinician", "Dr. Wei Chen"),
    ("dr.alvarez", "clinician", "Dr. Maria Alvarez"),
    ("n.johnson", "nurse", "Nurse Patricia Johnson"),
    ("fd.osei", "front_desk", "Aisha Osei"),
]


def seed():
    random.seed(7)
    os.makedirs(DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    with open(SCHEMA_PATH) as f:
        conn.executescript(f.read())

    staff_ids = {}
    for username, role, full_name in STAFF_SEED:
        cur = conn.execute(
            "INSERT INTO staff (username, password_hash, full_name, role) VALUES (?, ?, ?, ?)",
            (username, generate_password_hash("ClinicStaff!2024"), full_name, role),
        )
        staff_ids[username] = cur.lastrowid

    patient_ids = []
    for i in range(12):
        first = random.choice(FIRST_NAMES)
        last = random.choice(LAST_NAMES)
        dob = f"19{random.randint(50, 99)}-{random.randint(1,12):02d}-{random.randint(1,28):02d}"
        mrn = f"MRN-{20000 + i}"
        phone = f"555-02{random.randint(10,99)}"
        cur = conn.execute(
            """INSERT INTO ehr_patients (mrn, first_name, last_name, dob, phone, allergies)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (mrn, first, last, dob, phone, random.choice(ALLERGIES)),
        )
        patient_ids.append(cur.lastrowid)

    clinician_ids = [v for k, v in staff_ids.items() if k.startswith("dr.")]
    today = datetime.now()
    for i in range(25):
        patient_id = random.choice(patient_ids)
        author_id = random.choice(clinician_ids)
        created = (today - timedelta(days=random.randint(1, 200))).strftime("%Y-%m-%d %H:%M")
        conn.execute(
            """INSERT INTO clinical_notes
               (patient_id, author_staff_id, diagnosis, medication, note_text, created_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (patient_id, author_id, random.choice(DIAGNOSES), random.choice(MEDS),
             random.choice(NOTE_TEXT), created),
        )

    conn.commit()
    conn.close()
    print(f"Seeded {DB_PATH}: {len(STAFF_SEED)} staff, {len(patient_ids)} patients, 25 clinical notes.")


if __name__ == "__main__":
    seed()
