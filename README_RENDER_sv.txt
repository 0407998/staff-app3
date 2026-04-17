from __future__ import annotations

import os
import socket
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from functools import wraps
from pathlib import Path
from typing import Any

from flask import Flask, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

try:
    import psycopg
    from psycopg.rows import dict_row
except Exception:  # pragma: no cover
    psycopg = None
    dict_row = None

BASE_DIR = Path(__file__).resolve().parent
SQLITE_PATH = BASE_DIR / "staff_portal.db"
DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()
USE_POSTGRES = DATABASE_URL.startswith("postgres")

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-secret-key")

TRANSLATIONS = {
    "sv": {
        "app_title": "Personalportal", "login": "Logga in", "logout": "Logga ut", "admin": "Arbetsledare", "employee": "Anställd",
        "password": "Lösenord / kod", "name": "Namn", "code": "Kod", "dashboard": "Översikt", "employees": "Anställda",
        "tasks": "Uppgifter", "shifts": "Arbetspass", "time_entries": "Tidsbokföring", "comparison": "Jämförelse", "save": "Spara",
        "add": "Lägg till", "delete": "Ta bort", "planned": "Planerat", "actual": "Verkligt", "difference": "Skillnad",
        "notes": "Anteckningar", "date": "Datum", "start": "Start", "end": "Slut", "break_minutes": "Paus (min)",
        "hours": "Timmar", "status": "Status", "place": "Plats", "title": "Rubrik", "description": "Beskrivning",
        "role": "Roll", "phone": "Telefon", "employee_name": "Anställd", "welcome": "Välkommen", "invalid_login": "Felaktig inloggning.",
        "task_due": "Senast", "my_tasks": "Mina uppgifter", "my_shifts": "Mina arbetspass", "my_time_entries": "Mina bokföringar",
        "planned_vs_actual": "Planerad och verklig tid", "admin_password": "Adminlösenord", "employee_code": "Personalkod",
        "overview_text": "Data sparas i en riktig databas på servern eller lokalt på datorn.", "task_status_open": "Öppen",
        "task_status_done": "Klar", "task_status_progress": "Pågår", "no_data": "Ingen data ännu.",
        "change_admin_password": "Byt adminlösenord", "new_password": "Nytt lösenord", "confirm_password": "Bekräfta lösenord",
        "today": "I dag", "network_info": "Webbapp", "network_hint": "Öppna appen via dess webbadress i mobil eller dator.",
        "admin_login_help": "Admin loggar in med lösenord.", "employee_login_help": "Anställd loggar in med namn och personlig kod.",
        "mobile_tip": "Fungerar i Safari på iPhone och Chrome på Android.", "summary": "Sammanfattning", "total_hours": "Totalt antal timmar", "records": "Poster",
    },
    "fi": {
        "app_title": "Henkilöstöportaali", "login": "Kirjaudu sisään", "logout": "Kirjaudu ulos", "admin": "Työnjohto", "employee": "Työntekijä",
        "password": "Salasana / koodi", "name": "Nimi", "code": "Koodi", "dashboard": "Yhteenveto", "employees": "Työntekijät",
        "tasks": "Tehtävät", "shifts": "Työvuorot", "time_entries": "Työaikakirjaukset", "comparison": "Vertailu", "save": "Tallenna",
        "add": "Lisää", "delete": "Poista", "planned": "Suunniteltu", "actual": "Toteutunut", "difference": "Erotus",
        "notes": "Muistiinpanot", "date": "Päivämäärä", "start": "Alku", "end": "Loppu", "break_minutes": "Tauko (min)",
        "hours": "Tunnit", "status": "Tila", "place": "Paikka", "title": "Otsikko", "description": "Kuvaus",
        "role": "Rooli", "phone": "Puhelin", "employee_name": "Työntekijä", "welcome": "Tervetuloa", "invalid_login": "Virheellinen kirjautuminen.",
        "task_due": "Eräpäivä", "my_tasks": "Omat tehtävät", "my_shifts": "Omat työvuorot", "my_time_entries": "Omat kirjaukset",
        "planned_vs_actual": "Suunniteltu ja toteutunut aika", "admin_password": "Admin-salasana", "employee_code": "Työntekijäkoodi",
        "overview_text": "Tiedot tallennetaan oikeaan tietokantaan palvelimella tai paikallisesti.", "task_status_open": "Avoin",
        "task_status_done": "Valmis", "task_status_progress": "Kesken", "no_data": "Ei vielä tietoja.",
        "change_admin_password": "Vaihda admin-salasana", "new_password": "Uusi salasana", "confirm_password": "Vahvista salasana",
        "today": "Tänään", "network_info": "Verkkosovellus", "network_hint": "Avaa sovellus sen verkko-osoitteella puhelimessa tai tietokoneessa.",
        "admin_login_help": "Työnjohto kirjautuu salasanalla.", "employee_login_help": "Työntekijä kirjautuu nimellä ja omalla koodilla.",
        "mobile_tip": "Toimii iPhonen Safarissa ja Androidin Chromessa.", "summary": "Yhteenveto", "total_hours": "Tuntien summa", "records": "Kirjauksia",
    },
    "en": {
        "app_title": "Staff Portal", "login": "Log in", "logout": "Log out", "admin": "Admin", "employee": "Employee",
        "password": "Password / code", "name": "Name", "code": "Code", "dashboard": "Dashboard", "employees": "Employees",
        "tasks": "Tasks", "shifts": "Shifts", "time_entries": "Time entries", "comparison": "Comparison", "save": "Save",
        "add": "Add", "delete": "Delete", "planned": "Planned", "actual": "Actual", "difference": "Difference",
        "notes": "Notes", "date": "Date", "start": "Start", "end": "End", "break_minutes": "Break (min)",
        "hours": "Hours", "status": "Status", "place": "Place", "title": "Title", "description": "Description",
        "role": "Role", "phone": "Phone", "employee_name": "Employee", "welcome": "Welcome", "invalid_login": "Invalid login.",
        "task_due": "Due date", "my_tasks": "My tasks", "my_shifts": "My shifts", "my_time_entries": "My time entries",
        "planned_vs_actual": "Planned and actual time", "admin_password": "Admin password", "employee_code": "Employee code",
        "overview_text": "Data is stored in a real database on the server or locally on the computer.", "task_status_open": "Open",
        "task_status_done": "Done", "task_status_progress": "In progress", "no_data": "No data yet.",
        "change_admin_password": "Change admin password", "new_password": "New password", "confirm_password": "Confirm password",
        "today": "Today", "network_info": "Web app", "network_hint": "Open the app via its web address on phone or computer.",
        "admin_login_help": "Admin signs in with the admin password.", "employee_login_help": "Employee signs in with name and personal code.",
        "mobile_tip": "Works in Safari on iPhone and Chrome on Android.", "summary": "Summary", "total_hours": "Total hours", "records": "Records",
    },
}


def get_local_ip() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except OSError:
        return "127.0.0.1"


def get_lang() -> str:
    lang = request.args.get("lang") or session.get("lang") or "sv"
    if lang not in TRANSLATIONS:
        lang = "sv"
    session["lang"] = lang
    return lang


@app.context_processor
def inject_globals() -> dict[str, Any]:
    lang = get_lang() if request else "sv"
    external_url = os.environ.get("EXTERNAL_URL", "")
    ip = get_local_ip()
    return {
        "lang": lang,
        "tr": TRANSLATIONS[lang],
        "current_user": session.get("user_name"),
        "current_role": session.get("role"),
        "local_ip": ip,
        "network_url": external_url or f"http://{ip}:5000",
    }


def convert_query(query: str) -> str:
    return query.replace("?", "%s") if USE_POSTGRES else query


def get_db():
    if "db" not in g:
        if USE_POSTGRES:
            if psycopg is None:
                raise RuntimeError("psycopg is required when DATABASE_URL is set")
            g.db = psycopg.connect(DATABASE_URL, row_factory=dict_row)
        else:
            conn = sqlite3.connect(SQLITE_PATH)
            conn.row_factory = sqlite3.Row
            g.db = conn
    return g.db


def db_execute(query: str, params: tuple = ()):
    return get_db().execute(convert_query(query), params)


@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def db_commit() -> None:
    get_db().commit()


def init_db() -> None:
    if USE_POSTGRES:
        if psycopg is None:
            raise RuntimeError("psycopg is required for Postgres")
        with psycopg.connect(DATABASE_URL) as db:
            with db.cursor() as cur:
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS settings (
                        key TEXT PRIMARY KEY,
                        value TEXT NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS employees (
                        id SERIAL PRIMARY KEY,
                        name TEXT NOT NULL UNIQUE,
                        role TEXT,
                        phone TEXT,
                        code_hash TEXT NOT NULL,
                        created_at TEXT NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS tasks (
                        id SERIAL PRIMARY KEY,
                        employee_id INTEGER NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
                        title TEXT NOT NULL,
                        description TEXT,
                        due_date TEXT,
                        status TEXT NOT NULL,
                        created_at TEXT NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS shifts (
                        id SERIAL PRIMARY KEY,
                        employee_id INTEGER NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
                        shift_date TEXT NOT NULL,
                        start_time TEXT NOT NULL,
                        end_time TEXT NOT NULL,
                        break_minutes INTEGER NOT NULL DEFAULT 0,
                        place TEXT,
                        notes TEXT,
                        created_at TEXT NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS time_entries (
                        id SERIAL PRIMARY KEY,
                        employee_id INTEGER NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
                        entry_date TEXT NOT NULL,
                        start_time TEXT NOT NULL,
                        end_time TEXT NOT NULL,
                        break_minutes INTEGER NOT NULL DEFAULT 0,
                        notes TEXT,
                        created_at TEXT NOT NULL
                    );
                """)
                admin_password = os.environ.get("ADMIN_PASSWORD", "admin123")
                cur.execute("SELECT value FROM settings WHERE key='admin_password_hash'")
                if cur.fetchone() is None:
                    cur.execute(
                        "INSERT INTO settings (key, value) VALUES (%s, %s)",
                        ("admin_password_hash", generate_password_hash(admin_password)),
                    )
    else:
        db = sqlite3.connect(SQLITE_PATH)
        cur = db.cursor()
        cur.executescript(
            """
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS employees (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                role TEXT,
                phone TEXT,
                code_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                employee_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                description TEXT,
                due_date TEXT,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(employee_id) REFERENCES employees(id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS shifts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                employee_id INTEGER NOT NULL,
                shift_date TEXT NOT NULL,
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL,
                break_minutes INTEGER NOT NULL DEFAULT 0,
                place TEXT,
                notes TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY(employee_id) REFERENCES employees(id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS time_entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                employee_id INTEGER NOT NULL,
                entry_date TEXT NOT NULL,
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL,
                break_minutes INTEGER NOT NULL DEFAULT 0,
                notes TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY(employee_id) REFERENCES employees(id) ON DELETE CASCADE
            );
            """
        )
        admin_password = os.environ.get("ADMIN_PASSWORD", "admin123")
        cur.execute("SELECT value FROM settings WHERE key='admin_password_hash'")
        if cur.fetchone() is None:
            cur.execute(
                "INSERT INTO settings (key, value) VALUES (?, ?)",
                ("admin_password_hash", generate_password_hash(admin_password)),
            )
        db.commit()
        db.close()


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if session.get("role") != "admin":
            return redirect(url_for("login", lang=get_lang()))
        return view(*args, **kwargs)
    return wrapped


def employee_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if session.get("role") != "employee":
            return redirect(url_for("login", lang=get_lang()))
        return view(*args, **kwargs)
    return wrapped


def parse_time_to_hours(start_time: str, end_time: str, break_minutes: int) -> float:
    start_dt = datetime.strptime(start_time, "%H:%M")
    end_dt = datetime.strptime(end_time, "%H:%M")
    minutes = int((end_dt - start_dt).total_seconds() // 60) - int(break_minutes or 0)
    return max(minutes, 0) / 60.0


def fetch_employees():
    return db_execute("SELECT * FROM employees ORDER BY name").fetchall()


@app.route("/")
def index():
    if session.get("role") == "admin":
        return redirect(url_for("admin_dashboard", lang=get_lang()))
    if session.get("role") == "employee":
        return redirect(url_for("employee_dashboard", lang=get_lang()))
    return redirect(url_for("login", lang=get_lang()))


@app.route("/login", methods=["GET", "POST"])
def login():
    lang = get_lang()
    if request.method == "POST":
        login_type = request.form.get("login_type", "employee")
        password = request.form.get("password", "")

        if login_type == "admin":
            row = db_execute("SELECT value FROM settings WHERE key='admin_password_hash'").fetchone()
            stored_hash = row["value"] if row and not isinstance(row, tuple) else (row[0] if row else None)
            if stored_hash and check_password_hash(stored_hash, password):
                session.clear()
                session["role"] = "admin"
                session["user_name"] = "Admin"
                session["lang"] = lang
                return redirect(url_for("admin_dashboard", lang=lang))
        else:
            name = request.form.get("name", "").strip()
            employee = db_execute("SELECT * FROM employees WHERE name = ?", (name,)).fetchone()
            if employee and check_password_hash(employee["code_hash"], password):
                session.clear()
                session["role"] = "employee"
                session["employee_id"] = employee["id"]
                session["user_name"] = employee["name"]
                session["lang"] = lang
                return redirect(url_for("employee_dashboard", lang=lang))

        flash(TRANSLATIONS[lang]["invalid_login"], "error")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login", lang=get_lang()))


@app.route("/admin")
@admin_required
def admin_dashboard():
    employees = fetch_employees()
    tasks = db_execute(
        "SELECT tasks.*, employees.name AS employee_name FROM tasks JOIN employees ON employees.id = tasks.employee_id ORDER BY due_date IS NULL, due_date, tasks.id DESC"
    ).fetchall()
    shifts = db_execute(
        "SELECT shifts.*, employees.name AS employee_name FROM shifts JOIN employees ON employees.id = shifts.employee_id ORDER BY shift_date DESC, start_time DESC"
    ).fetchall()
    time_entries = db_execute(
        "SELECT time_entries.*, employees.name AS employee_name FROM time_entries JOIN employees ON employees.id = time_entries.employee_id ORDER BY entry_date DESC, start_time DESC"
    ).fetchall()

    comparisons = []
    for emp in employees:
        planned_rows = db_execute("SELECT start_time, end_time, break_minutes FROM shifts WHERE employee_id=?", (emp["id"],)).fetchall()
        actual_rows = db_execute("SELECT start_time, end_time, break_minutes FROM time_entries WHERE employee_id=?", (emp["id"],)).fetchall()
        planned = sum(parse_time_to_hours(r["start_time"], r["end_time"], r["break_minutes"]) for r in planned_rows)
        actual = sum(parse_time_to_hours(r["start_time"], r["end_time"], r["break_minutes"]) for r in actual_rows)
        comparisons.append({"name": emp["name"], "planned": round(planned, 2), "actual": round(actual, 2), "difference": round(actual - planned, 2)})

    return render_template("admin_dashboard.html", employees=employees, tasks=tasks, shifts=shifts, time_entries=time_entries, comparisons=comparisons)


@app.route("/admin/employees/add", methods=["POST"])
@admin_required
def add_employee():
    name = request.form.get("name", "").strip()
    role = request.form.get("role", "").strip()
    phone = request.form.get("phone", "").strip()
    code = request.form.get("code", "").strip()
    if name and code:
        try:
            db_execute(
                "INSERT INTO employees (name, role, phone, code_hash, created_at) VALUES (?, ?, ?, ?, ?)",
                (name, role, phone, generate_password_hash(code), datetime.now().isoformat(timespec="seconds")),
            )
            db_commit()
        except Exception:
            get_db().rollback()
            flash("Employee already exists / Työntekijä on jo olemassa / Anställd finns redan.", "error")
    return redirect(url_for("admin_dashboard", lang=get_lang()))


@app.route("/admin/employees/<int:employee_id>/delete", methods=["POST"])
@admin_required
def delete_employee(employee_id: int):
    db_execute("DELETE FROM tasks WHERE employee_id=?", (employee_id,))
    db_execute("DELETE FROM shifts WHERE employee_id=?", (employee_id,))
    db_execute("DELETE FROM time_entries WHERE employee_id=?", (employee_id,))
    db_execute("DELETE FROM employees WHERE id=?", (employee_id,))
    db_commit()
    return redirect(url_for("admin_dashboard", lang=get_lang()))


@app.route("/admin/tasks/add", methods=["POST"])
@admin_required
def add_task():
    db_execute(
        "INSERT INTO tasks (employee_id, title, description, due_date, status, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (request.form.get("employee_id"), request.form.get("title", "").strip(), request.form.get("description", "").strip(), request.form.get("due_date") or None, request.form.get("status", "Open"), datetime.now().isoformat(timespec="seconds")),
    )
    db_commit()
    return redirect(url_for("admin_dashboard", lang=get_lang()))


@app.route("/admin/tasks/<int:item_id>/delete", methods=["POST"])
@admin_required
def delete_task(item_id: int):
    db_execute("DELETE FROM tasks WHERE id=?", (item_id,))
    db_commit()
    return redirect(url_for("admin_dashboard", lang=get_lang()))


@app.route("/admin/shifts/add", methods=["POST"])
@admin_required
def add_shift():
    db_execute(
        "INSERT INTO shifts (employee_id, shift_date, start_time, end_time, break_minutes, place, notes, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (request.form.get("employee_id"), request.form.get("shift_date"), request.form.get("start_time"), request.form.get("end_time"), int(request.form.get("break_minutes") or 0), request.form.get("place", "").strip(), request.form.get("notes", "").strip(), datetime.now().isoformat(timespec="seconds")),
    )
    db_commit()
    return redirect(url_for("admin_dashboard", lang=get_lang()))


@app.route("/admin/shifts/<int:item_id>/delete", methods=["POST"])
@admin_required
def delete_shift(item_id: int):
    db_execute("DELETE FROM shifts WHERE id=?", (item_id,))
    db_commit()
    return redirect(url_for("admin_dashboard", lang=get_lang()))


@app.route("/admin/time/add", methods=["POST"])
@admin_required
def add_time_entry():
    db_execute(
        "INSERT INTO time_entries (employee_id, entry_date, start_time, end_time, break_minutes, notes, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (request.form.get("employee_id"), request.form.get("entry_date"), request.form.get("start_time"), request.form.get("end_time"), int(request.form.get("break_minutes") or 0), request.form.get("notes", "").strip(), datetime.now().isoformat(timespec="seconds")),
    )
    db_commit()
    return redirect(url_for("admin_dashboard", lang=get_lang()))


@app.route("/admin/time/<int:item_id>/delete", methods=["POST"])
@admin_required
def delete_time_entry(item_id: int):
    db_execute("DELETE FROM time_entries WHERE id=?", (item_id,))
    db_commit()
    return redirect(url_for("admin_dashboard", lang=get_lang()))


@app.route("/admin/password", methods=["POST"])
@admin_required
def change_admin_password():
    p1 = request.form.get("new_password", "")
    p2 = request.form.get("confirm_password", "")
    if p1 and p1 == p2:
        db_execute("UPDATE settings SET value=? WHERE key='admin_password_hash'", (generate_password_hash(p1),))
        db_commit()
    return redirect(url_for("admin_dashboard", lang=get_lang()))


@app.route("/employee")
@employee_required
def employee_dashboard():
    employee_id = session["employee_id"]
    employee = db_execute("SELECT * FROM employees WHERE id=?", (employee_id,)).fetchone()
    tasks = db_execute("SELECT * FROM tasks WHERE employee_id=? ORDER BY due_date IS NULL, due_date, id DESC", (employee_id,)).fetchall()
    shifts = db_execute("SELECT * FROM shifts WHERE employee_id=? ORDER BY shift_date DESC, start_time DESC", (employee_id,)).fetchall()
    time_entries = db_execute("SELECT * FROM time_entries WHERE employee_id=? ORDER BY entry_date DESC, start_time DESC", (employee_id,)).fetchall()
    planned = sum(parse_time_to_hours(r["start_time"], r["end_time"], r["break_minutes"]) for r in shifts)
    actual = sum(parse_time_to_hours(r["start_time"], r["end_time"], r["break_minutes"]) for r in time_entries)
    comparison = {"planned": round(planned, 2), "actual": round(actual, 2), "difference": round(actual - planned, 2)}
    return render_template("employee_dashboard.html", employee=employee, tasks=tasks, shifts=shifts, time_entries=time_entries, comparison=comparison, parse_hours=parse_time_to_hours)


with app.app_context():
    init_db()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=False)
