"""
PetPulse - Flask app for DBMS Task 5.
Demonstrates database interaction with embedded SQL.
"""

import random
from datetime import date, datetime, timedelta
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session
from werkzeug.security import check_password_hash, generate_password_hash
from db import get_connection

app = Flask(__name__)
app.secret_key = "petpulse-dbms-secret"

# Task 6: open connection for uncommitted transaction demo
_tx_demo_conn = None
DEMO_LICENSE = 101


def _appointment_preview_rows(limit=10):
    """Recent appointments, newest first (demo visibility)."""
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute(
        "SELECT appt_id, pet_id, license_no, time_slot, status "
        "FROM appointment ORDER BY appt_id DESC LIMIT %s",
        (limit,),
    )
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows


def _next_appt_ids(count):
    """Allocate sequential appt_ids: MAX(appt_id)+1, +2, ... (fresh read each call)."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT COALESCE(MAX(appt_id), 0) FROM appointment")
    base = cur.fetchone()[0]
    cur.close()
    conn.close()
    return [base + i for i in range(1, count + 1)]


def _safe_future_time_slot(appt_id):
    """Future datetime unlikely to collide with existing (license_no, time_slot) pairs."""
    base = datetime.now() + timedelta(days=400 + (int(appt_id) % 200))
    extra = timedelta(minutes=(int(appt_id) * 7) % (24 * 60), seconds=(int(appt_id) * 13) % 60)
    return (base + extra).strftime("%Y-%m-%d %H:%M:%S")


def _conflict_shared_time(id1, id2):
    """One shared valid near-future slot for conflict demo."""
    t = datetime.now() + timedelta(minutes=10 + (id1 % 30))
    return t.replace(second=0, microsecond=0).strftime("%Y-%m-%d %H:%M:%S")

def _preview_with_pending(rows, pending_snapshot):
    """
    Other DB connections cannot see uncommitted rows — prepend a visible pending row
    so the UI matches what the open transaction holds.
    """
    if not pending_snapshot:
        return rows
    pid = pending_snapshot.get("appt_id")
    if pid is None:
        return rows
    if any(r.get("appt_id") == pid for r in rows):
        return rows
    return [pending_snapshot] + rows[:9]


def _first_pet_id():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT pet_id FROM pet ORDER BY pet_id LIMIT 1")
    row = cur.fetchone()
    cur.close()
    conn.close()
    return row[0] if row else None


def login_required(f):
    """Redirect to login if not authenticated."""
    @wraps(f)
    def inner(*args, **kwargs):
        if "user" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return inner


def owner_required(f):
    """Require pet owner role."""
    @wraps(f)
    def inner(*args, **kwargs):
        if session.get("role") != "owner":
            return redirect(url_for("index"))
        return f(*args, **kwargs)
    return inner


def vet_required(f):
    """Require veterinarian role."""
    @wraps(f)
    def inner(*args, **kwargs):
        if session.get("role") != "vet":
            return redirect(url_for("index"))
        return f(*args, **kwargs)
    return inner


@app.route("/")
def index():
    """Home - login page if not logged in, else role-specific dashboard."""
    if "user" not in session:
        return redirect(url_for("login"))
    return render_template("index.html", user=session["user"], role=session["role"])


@app.route("/login", methods=["GET", "POST"])
def login():
    """Login for pet owner (owner_id + password) or vet (license_no + password)."""
    if request.method == "POST":
        role = request.form.get("role")
        password = request.form.get("password", "").strip()
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        if role == "owner":
            owner_id = request.form.get("owner_id")
            if owner_id and password:
                cursor.execute(
                    "SELECT owner_id, name, password_hash FROM pet_owner WHERE owner_id = %s",
                    (int(owner_id),)
                )
                row = cursor.fetchone()
                if row:
                    if row.get("password_hash") and check_password_hash(row["password_hash"], password):
                        session["user"] = row["name"]
                        session["owner_id"] = row["owner_id"]
                        session["role"] = "owner"
                        cursor.close()
                        conn.close()
                        return redirect(url_for("index"))
                    # Fallback: contact as password for legacy (no password_hash)
                    contact = request.form.get("contact", "")
                    cursor.execute("SELECT contact FROM pet_owner WHERE owner_id = %s", (int(owner_id),))
                    r = cursor.fetchone()
                    if r and r["contact"] == contact:
                        session["user"] = row["name"]
                        session["owner_id"] = row["owner_id"]
                        session["role"] = "owner"
                        cursor.close()
                        conn.close()
                        return redirect(url_for("index"))

        elif role == "vet":
            license_no = request.form.get("license_no")
            if license_no and password:
                cursor.execute(
                    "SELECT license_no, name, password_hash FROM veterinarian WHERE license_no = %s",
                    (int(license_no),)
                )
                row = cursor.fetchone()
                if row:
                    if row.get("password_hash") and check_password_hash(row["password_hash"], password):
                        session["user"] = row["name"]
                        session["license_no"] = row["license_no"]
                        session["role"] = "vet"
                        cursor.close()
                        conn.close()
                        return redirect(url_for("index"))
                    # Fallback: name as password for legacy
                    name = request.form.get("name", "")
                    if row["name"] == name.strip():
                        session["user"] = row["name"]
                        session["license_no"] = row["license_no"]
                        session["role"] = "vet"
                        cursor.close()
                        conn.close()
                        return redirect(url_for("index"))

        cursor.close()
        conn.close()
        return render_template("login.html", error="Invalid credentials.")

    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    """Register new pet owner or veterinarian."""
    if request.method == "POST":
        role = request.form.get("role")
        conn = get_connection()
        cursor = conn.cursor()

        try:
            if role == "owner":
                name = request.form.get("name", "").strip()
                contact = request.form.get("contact", "").strip()
                address = request.form.get("address", "").strip() or None
                password = request.form.get("password", "").strip()
                if not name or not contact:
                    return render_template("register.html", error="Name and contact required.")
                if len(password) < 4:
                    return render_template("register.html", error="Password must be at least 4 characters.")
                pw_hash = generate_password_hash(password)
                cursor.execute("SELECT COALESCE(MAX(owner_id), 0) + 1 FROM pet_owner")
                owner_id = cursor.fetchone()[0]
                cursor.execute(
                    "INSERT INTO pet_owner (owner_id, name, contact, address, password_hash) VALUES (%s, %s, %s, %s, %s)",
                    (owner_id, name, contact, address, pw_hash)
                )
                conn.commit()
                cursor.close()
                conn.close()
                return render_template("register.html", success=f"Registered! Your Owner ID is {owner_id}. Use Owner ID and your password to login.")

            elif role == "vet":
                license_no = int(request.form.get("license_no"))
                name = request.form.get("name", "").strip()
                specialization = request.form.get("specialization", "").strip() or None
                clinic_location = request.form.get("clinic_location", "").strip() or None
                password = request.form.get("password", "").strip()
                if not name:
                    return render_template("register.html", error="Name required.")
                if len(password) < 4:
                    return render_template("register.html", error="Password must be at least 4 characters.")
                pw_hash = generate_password_hash(password)
                cursor.execute(
                    "INSERT INTO veterinarian (license_no, name, specialization, clinic_location, consultation_fee, password_hash) VALUES (%s, %s, %s, %s, 700.00, %s)",
                    (license_no, name, specialization, clinic_location, pw_hash)
                )
                conn.commit()
                cursor.close()
                conn.close()
                return render_template("register.html", success=f"Registered! Use License No {license_no} and your password to login.")
        except Exception as e:
            conn.rollback()
            cursor.close()
            conn.close()
            return render_template("register.html", error=str(e))

    return render_template("register.html")


@app.route("/logout")
def logout():
    """Clear session and redirect to login."""
    session.clear()
    return redirect(url_for("login"))


@app.route("/change-password", methods=["GET", "POST"])
@login_required
def change_password():
    """Change password for logged-in user."""
    if request.method == "POST":
        current = request.form.get("current_password", "").strip()
        new_pass = request.form.get("new_password", "").strip()
        confirm = request.form.get("confirm_password", "").strip()

        if len(new_pass) < 4:
            return render_template("change_password.html", error="New password must be at least 4 characters.")
        if new_pass != confirm:
            return render_template("change_password.html", error="New passwords do not match.")

        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            if session.get("role") == "owner":
                cursor.execute("SELECT password_hash FROM pet_owner WHERE owner_id = %s", (session["owner_id"],))
            else:
                cursor.execute("SELECT password_hash FROM veterinarian WHERE license_no = %s", (session["license_no"],))
            row = cursor.fetchone()
            if not row or not row.get("password_hash"):
                cursor.close()
                conn.close()
                return render_template("change_password.html", user=session["user"], error="Password not set. Contact admin.")
            if not check_password_hash(row["password_hash"], current):
                cursor.close()
                conn.close()
                return render_template("change_password.html", user=session["user"], error="Current password is incorrect.")

            pw_hash = generate_password_hash(new_pass)
            if session.get("role") == "owner":
                cursor.execute("UPDATE pet_owner SET password_hash = %s WHERE owner_id = %s", (pw_hash, session["owner_id"]))
            else:
                cursor.execute("UPDATE veterinarian SET password_hash = %s WHERE license_no = %s", (pw_hash, session["license_no"]))
            conn.commit()
            cursor.close()
            conn.close()
            return render_template("change_password.html", user=session["user"], success="Password changed successfully!")
        except Exception as e:
            conn.rollback()
            cursor.close()
            conn.close()
            return render_template("change_password.html", user=session["user"], error=str(e))

    return render_template("change_password.html", user=session["user"])


def get_vets_for_booking():
    """Fetch all vets with specialization for owner to choose."""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT license_no, name, specialization FROM veterinarian ORDER BY name"
    )
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows


@app.route("/add-pet", methods=["GET", "POST"])
@login_required
@owner_required
def add_pet():
    """Owner adds a new pet to their account."""
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        breed = request.form.get("breed", "").strip() or None
        dob = request.form.get("dob") or None
        weight = request.form.get("weight")
        allergies = request.form.get("allergies", "").strip() or None

        if not name:
            return render_template("add_pet.html", error="Pet name required.", max_dob=date.today().isoformat())

        try:
            weight_val = float(weight) if weight else None
        except (TypeError, ValueError):
            weight_val = None

        # Reject future date of birth (pets cannot be born in the future)
        if dob:
            try:
                dob_date = datetime.strptime(dob, "%Y-%m-%d").date()
            except ValueError:
                return render_template("add_pet.html", error="Invalid date of birth.", max_dob=date.today().isoformat())
            if dob_date > date.today():
                return render_template("add_pet.html", error="Date of birth cannot be in the future.", max_dob=date.today().isoformat())

        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT COALESCE(MAX(pet_id), 200) + 1 FROM pet")
            pet_id = cursor.fetchone()[0]
            cursor.execute(
                "INSERT INTO pet (pet_id, name, breed, dob, weight, allergies, owner_id) VALUES (%s, %s, %s, %s, %s, %s, %s)",
                (pet_id, name, breed, dob, weight_val, allergies, session["owner_id"])
            )
            conn.commit()
            cursor.close()
            conn.close()
            return redirect(url_for("add_pet") + "?success=1")
        except Exception as e:
            conn.rollback()
            cursor.close()
            conn.close()
            return render_template("add_pet.html", error=str(e), max_dob=date.today().isoformat())

    success = request.args.get("success")
    return render_template("add_pet.html", success=success, max_dob=date.today().isoformat())


@app.route("/book", methods=["GET", "POST"])
@login_required
@owner_required
def book():
    """Book appointment - owner selects pet, vet, time. Must have pets first."""
    if request.method == "POST":
        pet_id = request.form.get("pet_id")
        license_no = request.form.get("license_no")
        time_slot = request.form.get("time_slot")
        category = request.form.get("category")

        if pet_id and license_no and time_slot and category:
            conn = get_connection()
            cursor = conn.cursor()
            time_slot_mysql = time_slot.replace("T", " ") + ":00" if "T" in time_slot else time_slot
            appt_id = random.randint(10000, 99999)
            try:
                cursor.execute(
                    "INSERT INTO appointment (appt_id, time_slot, status, category, pet_id, license_no) "
                    "VALUES (%s, %s, 'Scheduled', %s, %s, %s)",
                    (appt_id, time_slot_mysql, category, int(pet_id), int(license_no))
                )
                conn.commit()
                cursor.close()
                conn.close()
                return redirect(url_for("book") + "?success=1")
            except Exception as e:
                conn.rollback()
                cursor.close()
                conn.close()
                return render_template("book.html", error=str(e), pets=get_owner_pets(), vets=get_vets_for_booking())

        return render_template("book.html", error="All fields are required.", pets=get_owner_pets(), vets=get_vets_for_booking())

    error = request.args.get("error")
    success = request.args.get("success")
    return render_template("book.html", error=error, success=success, pets=get_owner_pets(), vets=get_vets_for_booking())


def get_owner_pets():
    """Fetch pets for logged-in owner."""
    if session.get("role") != "owner" or "owner_id" not in session:
        return []
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT pet_id, name, breed FROM pet WHERE owner_id = %s ORDER BY pet_id",
        (session["owner_id"],)
    )
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows


@app.route("/pets")
@login_required
def pets():
    """Owner: their pets only. Vet: all pets. Supports sort param."""
    sort = request.args.get("sort", "pet_id")
    valid_sorts = {"pet_id": "p.pet_id", "name": "p.name", "breed": "p.breed", "weight": "p.weight DESC", "dob": "p.dob DESC"}
    order_by = valid_sorts.get(sort, "p.pet_id")
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    if session.get("role") == "owner":
        cursor.execute(
            f"SELECT p.pet_id, p.name, p.breed, p.dob, p.weight, p.allergies, o.name AS owner_name "
            f"FROM pet p LEFT JOIN pet_owner o ON p.owner_id = o.owner_id "
            f"WHERE p.owner_id = %s ORDER BY {order_by}",
            (session["owner_id"],)
        )
    else:
        cursor.execute(
            f"SELECT p.pet_id, p.name, p.breed, p.dob, p.weight, p.allergies, o.name AS owner_name "
            f"FROM pet p LEFT JOIN pet_owner o ON p.owner_id = o.owner_id ORDER BY {order_by}"
        )
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template("pets.html", pets=rows, role=session.get("role"), current_sort=sort)


@app.route("/appointments")
@login_required
@owner_required
def owner_appointments():
    """Owner sees their appointments (for their pets). Supports sort param."""
    sort = request.args.get("sort", "time_desc")
    order_map = {
        "time_desc": "a.time_slot DESC",
        "time_asc": "a.time_slot ASC",
        "status": "a.status",
        "category": "a.category",
        "pet": "p.name",
    }
    order_by = order_map.get(sort, "a.time_slot DESC")
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        f"SELECT a.appt_id, a.time_slot, a.status, a.category, p.name AS pet_name, v.name AS vet_name "
        f"FROM appointment a JOIN pet p ON a.pet_id = p.pet_id JOIN veterinarian v ON a.license_no = v.license_no "
        f"WHERE p.owner_id = %s ORDER BY {order_by}",
        (session["owner_id"],)
    )
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template("appointments.html", appointments=rows, current_sort=sort)


@app.route("/vets")
@login_required
def vets():
    """Owner: all vets with workload. Vet: their own appointments."""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    if session.get("role") == "vet":
        sort = request.args.get("sort", "time_desc")
        order_map = {"time_desc": "a.time_slot DESC", "time_asc": "a.time_slot ASC", "status": "a.status", "category": "a.category", "pet": "p.name"}
        order_by = order_map.get(sort, "a.time_slot DESC")
        cursor.execute(
            f"SELECT a.appt_id, a.time_slot, a.status, a.category, p.name AS pet_name "
            f"FROM appointment a JOIN pet p ON a.pet_id = p.pet_id "
            f"WHERE a.license_no = %s ORDER BY {order_by}",
            (session["license_no"],)
        )
        rows = cursor.fetchall()
        cursor.close()
        conn.close()
        return render_template("vets.html", vets=None, appointments=rows, is_vet=True, current_sort=sort)
    else:
        sort = request.args.get("sort", "count_desc")
        order_map = {
            "count_desc": "appointment_count DESC",
            "count_asc": "appointment_count ASC",
            "name": "v.name",
            "specialization": "v.specialization",
        }
        order_by = order_map.get(sort, "appointment_count DESC")
        cursor.execute(
            f"SELECT v.name, v.license_no, v.specialization, COUNT(a.appt_id) AS appointment_count "
            f"FROM veterinarian v LEFT JOIN appointment a ON v.license_no = a.license_no "
            f"GROUP BY v.license_no, v.name, v.specialization ORDER BY {order_by}"
        )
        rows = cursor.fetchall()
        cursor.close()
        conn.close()
        return render_template("vets.html", vets=rows, appointments=None, is_vet=False, current_sort=sort)


# Role-specific queries: owner (pet care, booking) vs vet (clinical, workload)
QUERY_MAP = {
    "1": ("Pets with weight > 20 kg", "SELECT pet_id, name, breed, weight FROM pet WHERE weight > 20 ORDER BY weight DESC"),
    "2": ("All pet names (alphabetical)", "SELECT name FROM pet ORDER BY name"),
    "3": ("Distinct veterinarian specializations", "SELECT DISTINCT specialization FROM veterinarian WHERE specialization IS NOT NULL ORDER BY specialization"),
    "4": ("Vaccinations due (next_due_date > today)", "SELECT pet_id, vac_id, type, date_administered, next_due_date FROM vaccination WHERE next_due_date > CURDATE() ORDER BY next_due_date"),
    "5": ("Pets that have appointments (subquery)", "SELECT pet_id, name, breed FROM pet WHERE pet_id IN (SELECT pet_id FROM appointment) ORDER BY name"),
    "6": ("Owners with pet count (GROUP BY)", "SELECT o.owner_id, o.name, o.contact, COUNT(p.pet_id) AS pet_count FROM pet_owner o LEFT JOIN pet p ON o.owner_id = p.owner_id GROUP BY o.owner_id, o.name, o.contact ORDER BY pet_count DESC"),
    "7": ("Appointments by category (aggregation)", "SELECT category, COUNT(*) AS count FROM appointment GROUP BY category ORDER BY count DESC"),
    "8": ("Vets with appointment count (JOIN + GROUP)", "SELECT v.name, v.license_no, v.specialization, COUNT(a.appt_id) AS appt_count FROM veterinarian v LEFT JOIN appointment a ON v.license_no = a.license_no GROUP BY v.license_no ORDER BY appt_count DESC"),
    "9": ("Pets with allergies (filtered)", "SELECT pet_id, name, breed, allergies FROM pet WHERE allergies IS NOT NULL AND allergies != '' ORDER BY name"),
    "10": ("Upcoming scheduled appointments", "SELECT a.appt_id, a.time_slot, a.category, p.name AS pet_name, v.name AS vet_name FROM appointment a JOIN pet p ON a.pet_id = p.pet_id JOIN veterinarian v ON a.license_no = v.license_no WHERE a.status = 'Scheduled' AND a.time_slot > NOW() ORDER BY a.time_slot LIMIT 20"),
}
OWNER_QUERIES = ["1", "3", "4", "6", "7", "9", "10"]
VET_QUERIES = ["2", "3", "4", "5", "6", "7", "8", "9", "10"]


@app.route("/queries", methods=["GET", "POST"])
@login_required
def queries():
    """Advanced queries - filtered by role (owner vs vet)."""
    role = session.get("role")
    allowed = OWNER_QUERIES if role == "owner" else VET_QUERIES
    queries_list = {k: QUERY_MAP[k] for k in allowed}

    if request.method == "POST":
        qid = request.form.get("query_id")
        if qid and qid in queries_list:
            title, sql = QUERY_MAP[qid]
            conn = get_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute(sql)
            rows = cursor.fetchall()
            cursor.close()
            conn.close()
            return render_template("queries.html", queries_list=queries_list, selected=qid, result_title=title, result_rows=rows)

    return render_template("queries.html", queries_list=queries_list)


def _clear_demo_txn_session():
    """Reset UI/session state after commit or rollback (no stale pending row)."""
    session.pop("pending_txn_appt_id", None)
    session.pop("pending_row_snapshot", None)
    session.pop("table_highlight_appt_id", None)


# --- Task 6: transaction & conflict demo (MAX(appt_id)+1, no session counter) ---
@app.route("/transaction-demo", methods=["GET", "POST"])
def transaction_demo():
    global _tx_demo_conn

    message = ""
    check_rows = None
    conflict_lines = []

    if request.method == "POST":
        action = request.form.get("demo_action", "")

        if action == "start":
            if _tx_demo_conn is not None:
                message = "Error: commit or rollback the open transaction first."
            else:
                pid = _first_pet_id()
                if pid is None:
                    message = "Error: add at least one pet first."
                else:
                    appt_id = _next_appt_ids(1)[0]
                    ts = _safe_future_time_slot(appt_id)
                    conn = get_connection()
                    cursor = conn.cursor()
                    try:
                        conn.autocommit = False
                        conn.start_transaction()
                        cursor.execute(
                            "INSERT INTO appointment (appt_id, time_slot, status, category, pet_id, license_no) "
                            "VALUES (%s, %s, 'Scheduled', 'Regular', %s, %s)",
                            (appt_id, ts, pid, DEMO_LICENSE),
                        )
                        cursor.close()
                        _tx_demo_conn = conn
                        session["pending_txn_appt_id"] = appt_id
                        session["table_highlight_appt_id"] = appt_id
                        session["pending_row_snapshot"] = {
                            "appt_id": appt_id,
                            "pet_id": pid,
                            "license_no": DEMO_LICENSE,
                            "time_slot": ts,
                            "status": "Uncommitted",
                        }
                        message = f"Inserted (not committed) — appt_id {appt_id}"
                    except Exception as e:
                        try:
                            conn.rollback()
                        except Exception:
                            pass
                        cursor.close()
                        conn.close()
                        _clear_demo_txn_session()
                        message = f"Error: {e}"

        elif action == "commit":
            if _tx_demo_conn is None:
                message = "Error: start a transaction first."
            else:
                try:
                    _tx_demo_conn.commit()
                    message = "Committed successfully"
                except Exception as e:
                    message = f"Error: {e}"
                finally:
                    _tx_demo_conn.close()
                    _tx_demo_conn = None
                    _clear_demo_txn_session()

        elif action == "rollback":
            if _tx_demo_conn is None:
                message = "Error: start a transaction first."
            else:
                try:
                    _tx_demo_conn.rollback()
                    message = "Rolled back — last insert removed"
                except Exception as e:
                    message = f"Error: {e}"
                finally:
                    _tx_demo_conn.close()
                    _tx_demo_conn = None
                    _clear_demo_txn_session()

        elif action == "check":
            aid = session.get("pending_txn_appt_id")
            if not aid:
                message = "Check: start a transaction first."
                check_rows = []
            else:
                conn = get_connection()
                cur = conn.cursor(dictionary=True)
                cur.execute("SELECT * FROM appointment WHERE appt_id = %s", (aid,))
                check_rows = cur.fetchall()
                cur.close()
                conn.close()
                if session.get("pending_txn_appt_id") == aid and not check_rows:
                    message = f"Check: no row for appt_id {aid} (still uncommitted on another connection)."
                elif check_rows:
                    message = f"Check: row exists for appt_id {aid}"
                else:
                    message = f"Check: no row for appt_id {aid}"

        elif action == "conflict":
            if _tx_demo_conn is not None:
                conflict_lines = ["Error: commit or rollback the open transaction demo first."]
            else:
                pid = _first_pet_id()
                if pid is None:
                    conflict_lines = ["Error: add at least one pet first."]
                else:
                    id1, id2 = _next_appt_ids(2)
                    conflict_ts = _conflict_shared_time(id1, id2)
                    conn = get_connection()
                    cur = conn.cursor()
                    try:
                        conn.autocommit = False
                        conn.start_transaction()
                        cur.execute(
                            "INSERT INTO appointment (appt_id, time_slot, status, category, pet_id, license_no) "
                            "VALUES (%s, %s, 'Scheduled', 'Regular', %s, %s)",
                            (id1, conflict_ts, pid, DEMO_LICENSE),
                        )
                        conflict_lines.append(f"Step 1: First insert successful (appt_id = {id1})")
                        conflict_lines.append(
                            f"  → will attempt appt_id = {id2} next, same vet {DEMO_LICENSE} and time_slot {conflict_ts}"
                        )
                        cur.execute(
                            "INSERT INTO appointment (appt_id, time_slot, status, category, pet_id, license_no) "
                            "VALUES (%s, %s, 'Scheduled', 'Regular', %s, %s)",
                            (id2, conflict_ts, pid, DEMO_LICENSE),
                        )
                        conn.commit()
                        cur.close()
                        conn.close()
                        conflict_lines.append(
                            f"Step 2: Second insert unexpectedly succeeded (appt_id = {id2}) — trigger did not fire."
                        )
                        conflict_lines.append(
                            f"Both appt_id {id1} and appt_id {id2} were committed; check setup_triggers.py"
                        )
                    except Exception as e:
                        try:
                            conn.rollback()
                        except Exception:
                            pass
                        cur.close()
                        conn.close()
                        if not conflict_lines:
                            conflict_lines.append(f"Step 1 failed before any data persisted: {e}")
                        else:
                            conflict_lines.append(
                                "Step 2: Second insert failed due to conflict"
                            )
                            conflict_lines.append(
                                f"  → attempted appt_id = {id2} (first was appt_id = {id1}); "
                                f"same vet {DEMO_LICENSE} and same time_slot; {e}"
                            )
                            conflict_lines.append("Step 3: Transaction rolled back")
                            conflict_lines.append(
                                f"  → neither appt_id {id1} nor appt_id {id2} should appear in the table below"
                            )

        raw_after = _appointment_preview_rows(10)
        after_rows = _preview_with_pending(raw_after, session.get("pending_row_snapshot"))
        highlight_appt_id = session.get("pending_txn_appt_id") or session.get("table_highlight_appt_id")
        working_appt_id = session.get("pending_txn_appt_id")

        ctx = {
            "message": message,
            "check_rows": check_rows,
            "conflict_lines": conflict_lines,
            "after_rows": after_rows,
            "working_appt_id": working_appt_id,
            "highlight_appt_id": highlight_appt_id,
            "demo_license": DEMO_LICENSE,
        }
        if "user" in session:
            ctx["user"] = session["user"]
        return render_template("transaction.html", **ctx)

    raw_after = _appointment_preview_rows(10)
    after_rows = _preview_with_pending(raw_after, session.get("pending_row_snapshot"))
    ctx = {
        "message": "",
        "check_rows": None,
        "conflict_lines": [],
        "after_rows": after_rows,
        "working_appt_id": session.get("pending_txn_appt_id"),
        "highlight_appt_id": session.get("pending_txn_appt_id") or session.get("table_highlight_appt_id"),
        "demo_license": DEMO_LICENSE,
    }
    if "user" in session:
        ctx["user"] = session["user"]
    return render_template("transaction.html", **ctx)


if __name__ == "__main__":
    app.run(host='0.0.0.0', port=5000, debug=True)
