import os
import sqlite3
from functools import wraps

from flask import Flask, g, redirect, render_template, request, session, url_for, flash
from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "xlh02.db")

app = Flask(__name__)
app.secret_key = os.urandom(24)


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


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("staff_id"):
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


@app.route("/", methods=["GET"])
def index():
    if session.get("staff_id"):
        return redirect(url_for("patient_list"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        db = get_db()
        username = request.form["username"].strip()
        password = request.form["password"]
        staff = db.execute(
            "SELECT * FROM staff WHERE username = ?", (username,)
        ).fetchone()
        if staff and check_password_hash(staff["password_hash"], password):
            session["staff_id"] = staff["id"]
            session["role"] = staff["role"]
            session["full_name"] = staff["full_name"]
            return redirect(url_for("patient_list"))
        flash("Invalid username or password.")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/patients")
@login_required
def patient_list():
    db = get_db()
    patients = db.execute(
        "SELECT * FROM ehr_patients ORDER BY last_name"
    ).fetchall()
    return render_template("patient_list.html", patients=patients)


@app.route("/patients/<int:patient_id>")
@login_required
def patient_chart(patient_id):
    db = get_db()
    patient = db.execute(
        "SELECT * FROM ehr_patients WHERE id = ?", (patient_id,)
    ).fetchone()
    if patient is None:
        return render_template("not_found.html"), 404
    notes = db.execute(
        """SELECT n.*, s.full_name AS author_name
           FROM clinical_notes n JOIN staff s ON n.author_staff_id = s.id
           WHERE n.patient_id = ?
           ORDER BY n.created_at DESC""",
        (patient_id,),
    ).fetchall()
    return render_template("patient_chart.html", patient=patient, notes=notes)


@app.route("/patients/<int:patient_id>/notes/new", methods=["GET", "POST"])
@login_required
def new_note(patient_id):
    # Adding a clinical note is intended for clinicians only; the "Add note"
    # link is hidden in the chart view for other roles.
    db = get_db()
    patient = db.execute(
        "SELECT * FROM ehr_patients WHERE id = ?", (patient_id,)
    ).fetchone()
    if patient is None:
        return render_template("not_found.html"), 404
    if request.method == "POST":
        db.execute(
            """INSERT INTO clinical_notes
               (patient_id, author_staff_id, diagnosis, medication, note_text)
               VALUES (?, ?, ?, ?, ?)""",
            (patient_id, session["staff_id"], request.form.get("diagnosis"),
             request.form.get("medication"), request.form["note_text"]),
        )
        db.commit()
        flash("Note added to chart.")
        return redirect(url_for("patient_chart", patient_id=patient_id))
    return render_template("note_new.html", patient=patient)


with app.app_context():
    ensure_db_initialized()


if __name__ == "__main__":
    # Internal tool, VPN-only network — debug mode left on to make
    # troubleshooting easier for the on-call engineer.
    app.run(host="0.0.0.0", debug=True, port=5002)
