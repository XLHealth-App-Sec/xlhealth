"""Seeds xlh04.db with synthetic payers and claims.

All data below is fictional/synthetic, generated for training purposes only.
"""
import os
import random
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "xlh04.db")
SCHEMA_PATH = os.path.join(BASE_DIR, "schema.sql")

PAYERS = [
    ("Meridian Health Plans", "https://payers.example-mail.test/meridian/eligibility"),
    ("Coastal Mutual Insurance", "https://payers.example-mail.test/coastal/eligibility"),
    ("Union Family Assurance", "https://payers.example-mail.test/union/eligibility"),
]

FIRST_NAMES = ["Maria", "James", "Linda", "Robert", "Patricia", "Michael",
               "Jennifer", "David", "Susan", "Carlos"]
LAST_NAMES = ["Alvarez", "Chen", "Okafor", "Nguyen", "Smith", "Johnson",
              "Patel", "Garcia", "Kowalski", "Osei"]
PROCEDURE_CODES = ["99213", "99214", "90471", "93000", "80053", "71046"]


def seed():
    random.seed(23)
    os.makedirs(DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    with open(SCHEMA_PATH) as f:
        conn.executescript(f.read())

    payer_ids = []
    for name, url in PAYERS:
        cur = conn.execute(
            "INSERT INTO payers (name, verification_url) VALUES (?, ?)", (name, url)
        )
        payer_ids.append(cur.lastrowid)

    for i in range(20):
        first = random.choice(FIRST_NAMES)
        last = random.choice(LAST_NAMES)
        ssn = f"{random.randint(100,999)}-{random.randint(10,99)}-{random.randint(1000,9999)}"
        insurance_id = f"XLH-INS-{100000 + i}"
        payer_id = random.choice(payer_ids)
        procedure_code = random.choice(PROCEDURE_CODES)
        amount = round(random.uniform(75, 950), 2)
        status = random.choice(["submitted", "paid", "denied", "pending"])
        conn.execute(
            """INSERT INTO claims
               (patient_name, patient_ssn, insurance_id, payer_id, procedure_code, amount, status)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (f"{first} {last}", ssn, insurance_id, payer_id, procedure_code, amount, status),
        )

    conn.commit()
    conn.close()
    print(f"Seeded {DB_PATH}: {len(payer_ids)} payers, 20 claims.")


if __name__ == "__main__":
    seed()
