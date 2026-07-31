import os
import sqlite3

import requests
import yaml
from flask import Flask, g, jsonify, request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "xlh04.db")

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


def claim_to_dict(row):
    return {
        "id": row["id"],
        "patient_name": row["patient_name"],
        "patient_ssn": row["patient_ssn"],
        "insurance_id": row["insurance_id"],
        "payer_id": row["payer_id"],
        "procedure_code": row["procedure_code"],
        "amount": row["amount"],
        "status": row["status"],
        "created_at": row["created_at"],
    }


@app.route("/api/payers", methods=["GET"])
def list_payers():
    db = get_db()
    rows = db.execute("SELECT * FROM payers").fetchall()
    return jsonify([dict(r) for r in rows])


@app.route("/api/claims", methods=["GET"])
def list_claims():
    db = get_db()
    rows = db.execute("SELECT * FROM claims ORDER BY created_at DESC").fetchall()
    return jsonify([claim_to_dict(r) for r in rows])


@app.route("/api/claims", methods=["POST"])
def submit_claim():
    body = request.get_json(force=True, silent=True) or {}
    required = ["patient_name", "patient_ssn", "insurance_id", "payer_id",
                "procedure_code", "amount"]
    if not all(body.get(f) for f in required):
        return jsonify({"error": f"required fields: {', '.join(required)}"}), 400

    db = get_db()
    cur = db.execute(
        """INSERT INTO claims
           (patient_name, patient_ssn, insurance_id, payer_id, procedure_code, amount)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (body["patient_name"], body["patient_ssn"], body["insurance_id"],
         body["payer_id"], body["procedure_code"], body["amount"]),
    )
    db.commit()
    # Full claim payload logged for the billing ops audit trail.
    app.logger.info("Claim submitted: %s", body)
    row = db.execute("SELECT * FROM claims WHERE id = ?", (cur.lastrowid,)).fetchone()
    return jsonify(claim_to_dict(row)), 201


@app.route("/api/claims/<int:claim_id>", methods=["GET"])
def get_claim(claim_id):
    db = get_db()
    row = db.execute("SELECT * FROM claims WHERE id = ?", (claim_id,)).fetchone()
    if row is None:
        return jsonify({"error": "not found"}), 404
    return jsonify(claim_to_dict(row))


@app.route("/api/claims/<int:claim_id>/verify-eligibility", methods=["POST"])
def verify_eligibility(claim_id):
    db = get_db()
    claim = db.execute("SELECT * FROM claims WHERE id = ?", (claim_id,)).fetchone()
    if claim is None:
        return jsonify({"error": "not found"}), 404

    body = request.get_json(force=True, silent=True) or {}
    # Billing ops can point eligibility checks at a custom payer endpoint
    # when onboarding a payer whose integration isn't registered yet.
    override_url = body.get("callback_url")
    if override_url:
        target_url = override_url
    else:
        payer = db.execute(
            "SELECT * FROM payers WHERE id = ?", (claim["payer_id"],)
        ).fetchone()
        target_url = payer["verification_url"]

    try:
        resp = requests.get(target_url, timeout=5)
        return jsonify({
            "claim_id": claim_id,
            "target_url": target_url,
            "status_code": resp.status_code,
            "response_body": resp.text[:2000],
        })
    except requests.RequestException as e:
        return jsonify({"error": "eligibility check failed", "detail": str(e)}), 502


@app.route("/api/claims/import", methods=["POST"])
def import_claims():
    """Bulk-imports claims exported from the legacy billing system, which
    ships batches as YAML rather than JSON."""
    raw = request.get_data(as_text=True)
    if not raw:
        return jsonify({"error": "request body must contain a YAML claims batch"}), 400

    data = yaml.load(raw, Loader=yaml.Loader)
    if not isinstance(data, list):
        return jsonify({"error": "expected a YAML list of claim objects"}), 400

    db = get_db()
    inserted = []
    for entry in data:
        cur = db.execute(
            """INSERT INTO claims
               (patient_name, patient_ssn, insurance_id, payer_id, procedure_code, amount)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (entry["patient_name"], entry["patient_ssn"], entry["insurance_id"],
             entry["payer_id"], entry["procedure_code"], entry["amount"]),
        )
        inserted.append(cur.lastrowid)
    db.commit()
    return jsonify({"imported": len(inserted), "claim_ids": inserted}), 201


with app.app_context():
    ensure_db_initialized()


if __name__ == "__main__":
    app.run(host="0.0.0.0", debug=False, port=5004)
