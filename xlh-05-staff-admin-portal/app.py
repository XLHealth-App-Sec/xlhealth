import os
import sqlite3
from functools import wraps

from flask import Flask, g, redirect, render_template, request, session, url_for, flash
from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "xlh05.db")

app = Flask(__name__)
app.secret_key = os.urandom(24)

DEFAULT_RESET_PASSWORD = "Reset123!"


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
        if not session.get("employee_id"):
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


@app.route("/")
@login_required
def index():
    return redirect(url_for("employee_list"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        db = get_db()
        username = request.form["username"].strip()
        password = request.form["password"]
        employee = db.execute(
            "SELECT * FROM employees WHERE username = ?", (username,)
        ).fetchone()
        if employee and check_password_hash(employee["password_hash"], password):
            session["employee_id"] = employee["id"]
            session["full_name"] = employee["full_name"]
            return redirect(url_for("employee_list"))
        flash("Invalid username or password.")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/employees")
@login_required
def employee_list():
    db = get_db()
    employees = db.execute(
        "SELECT * FROM employees ORDER BY department, full_name"
    ).fetchall()
    return render_template("employee_list.html", employees=employees)


@app.route("/employees/<int:employee_id>")
@login_required
def employee_detail(employee_id):
    db = get_db()
    employee = db.execute(
        "SELECT * FROM employees WHERE id = ?", (employee_id,)
    ).fetchone()
    if employee is None:
        return render_template("not_found.html"), 404
    return render_template("employee_detail.html", employee=employee)


@app.route("/employees/<int:employee_id>/edit", methods=["GET", "POST"])
@login_required
def employee_edit(employee_id):
    db = get_db()
    employee = db.execute(
        "SELECT * FROM employees WHERE id = ?", (employee_id,)
    ).fetchone()
    if employee is None:
        return render_template("not_found.html"), 404
    if request.method == "POST":
        db.execute(
            """UPDATE employees SET full_name = ?, department = ?, job_title = ?, salary = ?
               WHERE id = ?""",
            (request.form["full_name"], request.form["department"],
             request.form["job_title"], request.form["salary"], employee_id),
        )
        db.commit()
        flash("Employee record updated.")
        return redirect(url_for("employee_detail", employee_id=employee_id))
    return render_template("employee_edit.html", employee=employee)


@app.route("/employees/<int:employee_id>/deactivate")
@login_required
def employee_deactivate(employee_id):
    db = get_db()
    db.execute("UPDATE employees SET is_active = 0 WHERE id = ?", (employee_id,))
    db.commit()
    flash("Employee account deactivated.")
    return redirect(url_for("employee_list"))


@app.route("/employees/<int:employee_id>/reset-password")
@login_required
def employee_reset_password(employee_id):
    db = get_db()
    db.execute(
        "UPDATE employees SET password_hash = ? WHERE id = ?",
        (generate_password_hash(DEFAULT_RESET_PASSWORD), employee_id),
    )
    db.commit()
    flash(f"Password reset to the department default.")
    return redirect(url_for("employee_detail", employee_id=employee_id))


with app.app_context():
    ensure_db_initialized()


if __name__ == "__main__":
    app.run(host="0.0.0.0", debug=False, port=5005)
