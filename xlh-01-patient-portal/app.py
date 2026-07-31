import hashlib
import os
import sqlite3
from functools import wraps

from flask import Flask, g, redirect, render_template, request, session, url_for, flash
from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "xlh01.db")

app = Flask(__name__)
app.secret_key = "xlhealth-dev-2021"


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
        if not session.get("patient_id"):
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def make_reset_token(email: str) -> str:
    return hashlib.md5(email.strip().lower().encode()).hexdigest()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        db = get_db()
        first_name = request.form["first_name"]
        last_name = request.form["last_name"]
        dob = request.form["dob"]
        email = request.form["email"].strip().lower()
        phone = request.form["phone"]
        insurance_id = request.form["insurance_id"]
        password = request.form["password"]

        existing = db.execute(
            "SELECT id FROM patients WHERE email = ?", (email,)
        ).fetchone()
        if existing:
            flash("An account with that email already exists.")
            return render_template("register.html")

        db.execute(
            """INSERT INTO patients
               (first_name, last_name, dob, email, phone, insurance_id, password_hash)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (first_name, last_name, dob, email, phone, insurance_id,
             generate_password_hash(password)),
        )
        db.commit()
        flash("Account created. You can now log in.")
        return redirect(url_for("login"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        db = get_db()
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        patient = db.execute(
            "SELECT * FROM patients WHERE email = ?", (email,)
        ).fetchone()
        if patient and check_password_hash(patient["password_hash"], password):
            session["patient_id"] = patient["id"]
            return redirect(url_for("dashboard"))
        flash("Invalid email or password.")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


@app.route("/dashboard")
@login_required
def dashboard():
    db = get_db()
    patient = db.execute(
        "SELECT * FROM patients WHERE id = ?", (session["patient_id"],)
    ).fetchone()
    appointments = db.execute(
        """SELECT a.*, p.name AS provider_name, p.specialty
           FROM appointments a JOIN providers p ON a.provider_id = p.id
           WHERE a.patient_id = ?
           ORDER BY a.appointment_date DESC""",
        (session["patient_id"],),
    ).fetchall()
    messages = db.execute(
        "SELECT * FROM messages WHERE patient_id = ? ORDER BY created_at DESC",
        (session["patient_id"],),
    ).fetchall()
    return render_template(
        "dashboard.html", patient=patient, appointments=appointments, messages=messages
    )


@app.route("/appointments/<int:appt_id>")
@login_required
def appointment_detail(appt_id):
    db = get_db()
    appt = db.execute(
        """SELECT a.*, p.name AS provider_name, p.specialty,
                  pt.first_name, pt.last_name
           FROM appointments a
           JOIN providers p ON a.provider_id = p.id
           JOIN patients pt ON a.patient_id = pt.id
           WHERE a.id = ?""",
        (appt_id,),
    ).fetchone()
    if appt is None:
        return render_template("not_found.html"), 404
    return render_template("appointment_detail.html", appt=appt)


@app.route("/appointments/search")
def appointment_search():
    """Public 'find my appointment' lookup, used by the front-desk widget
    embedded on the clinic locations page so visitors can confirm an
    upcoming visit without creating a portal account first."""
    last_name = request.args.get("last_name", "")
    results = []
    if last_name:
        db = get_db()
        query = (
            "SELECT a.id, a.appointment_date, a.reason, a.status, "
            "p.name AS provider_name, pt.first_name, pt.last_name "
            "FROM appointments a "
            "JOIN providers p ON a.provider_id = p.id "
            "JOIN patients pt ON a.patient_id = pt.id "
            f"WHERE pt.last_name = '{last_name}'"
        )
        results = db.execute(query).fetchall()
    return render_template("search_results.html", last_name=last_name, results=results)


@app.route("/messages/new", methods=["GET", "POST"])
@login_required
def new_message():
    if request.method == "POST":
        db = get_db()
        db.execute(
            """INSERT INTO messages (patient_id, subject, body, from_patient)
               VALUES (?, ?, ?, 1)""",
            (session["patient_id"], request.form["subject"], request.form["body"]),
        )
        db.commit()
        flash("Message sent to your care team.")
        return redirect(url_for("dashboard"))
    return render_template("message_new.html")


@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        db = get_db()
        email = request.form["email"].strip().lower()
        patient = db.execute(
            "SELECT * FROM patients WHERE email = ?", (email,)
        ).fetchone()
        if patient:
            token = make_reset_token(email)
            db.execute(
                "UPDATE patients SET reset_token = ? WHERE id = ?", (token, patient["id"])
            )
            db.commit()
            reset_link = url_for("reset_password", email=email, token=token, _external=True)
            # Outbound email is not wired up in this training environment;
            # the reset link is logged the way a dev-mode mail backend would.
            app.logger.info("Password reset link for %s: %s", email, reset_link)
        flash("If that email is registered, a reset link has been sent.")
        return redirect(url_for("login"))
    return render_template("forgot_password.html")


@app.route("/reset-password", methods=["GET", "POST"])
def reset_password():
    email = request.args.get("email", "")
    token = request.args.get("token", "")
    if request.method == "POST":
        db = get_db()
        email = request.form["email"].strip().lower()
        token = request.form["token"]
        patient = db.execute(
            "SELECT * FROM patients WHERE email = ? AND reset_token = ?", (email, token)
        ).fetchone()
        if patient:
            new_password = request.form["password"]
            db.execute(
                "UPDATE patients SET password_hash = ?, reset_token = NULL WHERE id = ?",
                (generate_password_hash(new_password), patient["id"]),
            )
            db.commit()
            flash("Password updated. You can now log in.")
            return redirect(url_for("login"))
        flash("Invalid or expired reset link.")
    return render_template("reset_password.html", email=email, token=token)


with app.app_context():
    ensure_db_initialized()


if __name__ == "__main__":
    app.run(host="0.0.0.0", debug=False, port=5001)
