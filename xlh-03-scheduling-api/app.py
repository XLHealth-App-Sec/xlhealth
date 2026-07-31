import os
import sqlite3

from flask import Flask, g, jsonify, request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "xlh03.db")

app = Flask(__name__)


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def ensure_db_initialized():
    os.makedirs(DATA_DIR, exist_ok=True)
    if not os.path.exists(DB_PATH):
        import seed
        seed.seed()


def authenticate():
    """Returns the authenticated patient_id for the bearer token in the
    Authorization header, or None if missing/invalid."""
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        return None
    token = auth[len("Bearer "):].strip()
    db = get_db()
    row = db.execute(
        "SELECT patient_id FROM patient_tokens WHERE token = ?", (token,)
    ).fetchone()
    return row["patient_id"] if row else None


def appointment_to_dict(row):
    return {
        "id": row["id"],
        "patient_id": row["patient_id"],
        "provider_id": row["provider_id"],
        "slot_time": row["slot_time"],
        "reason": row["reason"],
        "status": row["status"],
    }


@app.route("/api/providers", methods=["GET"])
def list_providers():
    db = get_db()
    rows = db.execute("SELECT * FROM providers").fetchall()
    return jsonify([dict(r) for r in rows])


@app.route("/api/appointments", methods=["GET"])
def list_appointments():
    patient_id = authenticate()
    if patient_id is None:
        return jsonify({"error": "unauthorized"}), 401
    db = get_db()
    rows = db.execute(
        "SELECT * FROM appointments WHERE patient_id = ? ORDER BY slot_time",
        (patient_id,),
    ).fetchall()
    return jsonify([appointment_to_dict(r) for r in rows])


@app.route("/api/appointments", methods=["POST"])
def create_appointment():
    patient_id = authenticate()
    if patient_id is None:
        return jsonify({"error": "unauthorized"}), 401
    body = request.get_json(force=True, silent=True) or {}
    provider_id = body.get("provider_id")
    slot_time = body.get("slot_time")
    reason = body.get("reason")
    if not provider_id or not slot_time or not reason:
        return jsonify({"error": "provider_id, slot_time, and reason are required"}), 400
    db = get_db()
    cur = db.execute(
        """INSERT INTO appointments (patient_id, provider_id, slot_time, reason)
           VALUES (?, ?, ?, ?)""",
        (patient_id, provider_id, slot_time, reason),
    )
    db.commit()
    row = db.execute("SELECT * FROM appointments WHERE id = ?", (cur.lastrowid,)).fetchone()
    return jsonify(appointment_to_dict(row)), 201


@app.route("/api/appointments/<int:appt_id>", methods=["GET"])
def get_appointment(appt_id):
    patient_id = authenticate()
    if patient_id is None:
        return jsonify({"error": "unauthorized"}), 401
    db = get_db()
    row = db.execute("SELECT * FROM appointments WHERE id = ?", (appt_id,)).fetchone()
    if row is None:
        return jsonify({"error": "not found"}), 404
    return jsonify(appointment_to_dict(row))


@app.route("/api/appointments/<int:appt_id>", methods=["PATCH"])
def update_appointment(appt_id):
    patient_id = authenticate()
    if patient_id is None:
        return jsonify({"error": "unauthorized"}), 401
    db = get_db()
    row = db.execute("SELECT * FROM appointments WHERE id = ?", (appt_id,)).fetchone()
    if row is None:
        return jsonify({"error": "not found"}), 404

    updates = request.get_json(force=True, silent=True) or {}
    allowed_columns = {"patient_id", "provider_id", "slot_time", "reason", "status"}
    fields = {k: v for k, v in updates.items() if k in allowed_columns}
    if fields:
        set_clause = ", ".join(f"{col} = ?" for col in fields)
        db.execute(
            f"UPDATE appointments SET {set_clause} WHERE id = ?",
            (*fields.values(), appt_id),
        )
        db.commit()
    row = db.execute("SELECT * FROM appointments WHERE id = ?", (appt_id,)).fetchone()
    return jsonify(appointment_to_dict(row))


with app.app_context():
    ensure_db_initialized()


if __name__ == "__main__":
    app.run(host="0.0.0.0", debug=False, port=5003)
