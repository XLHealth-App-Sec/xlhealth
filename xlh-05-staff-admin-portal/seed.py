"""Seeds xlh05.db with synthetic employee accounts.

All data below is fictional/synthetic, generated for training purposes only.
"""
import os
import random
import sqlite3

from werkzeug.security import generate_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "xlh05.db")
SCHEMA_PATH = os.path.join(BASE_DIR, "schema.sql")

EMPLOYEES = [
    # username, full_name, department, job_title
    ("j.romero", "Jordan Romero", "IT", "Systems Administrator"),
    ("k.wu", "Kelly Wu", "HR", "HR Generalist"),
    ("t.bishop", "Taylor Bishop", "Clinical Ops", "Office Coordinator"),
    ("m.diallo", "Mamadou Diallo", "Billing", "Billing Specialist"),
    ("s.oconnor", "Sam O'Connor", "Engineering", "Support Engineer"),
]

DEPARTMENTS = ["IT", "HR", "Clinical Ops", "Billing", "Engineering"]


def seed():
    random.seed(31)
    os.makedirs(DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    with open(SCHEMA_PATH) as f:
        conn.executescript(f.read())

    for username, full_name, department, job_title in EMPLOYEES:
        ssn = f"{random.randint(100,999)}-{random.randint(10,99)}-{random.randint(1000,9999)}"
        salary = round(random.uniform(48000, 95000), 2)
        conn.execute(
            """INSERT INTO employees
               (username, password_hash, full_name, department, job_title, ssn, salary)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (username, generate_password_hash("StaffPortal!2024"), full_name, department,
             job_title, ssn, salary),
        )

    # Legacy built-in administrator account, created when the portal was
    # first stood up and never rotated since.
    conn.execute(
        """INSERT INTO employees
           (username, password_hash, full_name, department, job_title, ssn, salary)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        ("admin", generate_password_hash("admin123"), "System Administrator",
         "IT", "Administrator", "000-00-0000", 0),
    )

    conn.commit()
    conn.close()
    print(f"Seeded {DB_PATH}: {len(EMPLOYEES) + 1} employee accounts.")


if __name__ == "__main__":
    seed()
