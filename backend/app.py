from flask import Flask, request, redirect, session
import sqlite3, os, hashlib, datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(BASE_DIR, "..", "frontend")
DB_PATH = os.path.join(BASE_DIR, "..", "database", "dayflow.db")

app = Flask(__name__, static_folder="../static")
app.secret_key = "dayflow_secret_key"

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def hash_pw(p):
    return hashlib.sha256(p.encode()).hexdigest()

def render_html(path):
    return open(os.path.join(FRONTEND_DIR, path), encoding="utf-8").read()

@app.route("/")
def home():
    return redirect("/login")

@app.route("/init")
def init():
    c = db()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        emp_id TEXT,
        email TEXT UNIQUE,
        password TEXT,
        role TEXT,
        verified INTEGER DEFAULT 1
    );
    CREATE TABLE IF NOT EXISTS attendance(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        date TEXT,
        status TEXT
    );
    CREATE TABLE IF NOT EXISTS leaves(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        type TEXT,
        start_date TEXT,
        end_date TEXT,
        remark TEXT,
        status TEXT
    );
    """)
    c.commit()
    c.close()
    return "Database initialized"

@app.route("/fix-users-table")
def fix_users_table():
    c = db()
    try:
        c.execute("ALTER TABLE users ADD COLUMN verified INTEGER DEFAULT 1")
        c.commit()
    except:
        pass
    c.close()
    return "Users table fixed"

@app.route("/fix-attendance-table")
def fix_attendance_table():
    c = db()
    try:
        c.execute("ALTER TABLE attendance ADD COLUMN status TEXT DEFAULT 'Present'")
        c.commit()
    except:
        pass
    c.close()
    return "Attendance table fixed"

@app.route("/signup", methods=["GET","POST"])
def signup():
    if request.method == "POST":
        emp_id = request.form.get("emp_id")
        email = request.form.get("email")
        password = request.form.get("password")
        role = request.form.get("role")

        if not emp_id or not email or not password or not role:
            return "Missing fields"

        c = db()
        try:
            c.execute(
                "INSERT INTO users(emp_id,email,password,role,verified) VALUES(?,?,?,?,1)",
                (emp_id, email, hash_pw(password), role)
            )
            c.commit()
        except:
            c.close()
            return "User already exists"
        c.close()
        return redirect("/login")

    return render_html("auth/signup.html")

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")

        if not email or not password:
            return "Missing credentials"

        c = db()
        user = c.execute(
            "SELECT * FROM users WHERE email=? AND password=?",
            (email, hash_pw(password))
        ).fetchone()
        c.close()

        if not user:
            return "Invalid credentials"

        if "verified" in user.keys() and user["verified"] == 0:
            return "Email not verified"

        session["id"] = user["id"]
        session["role"] = user["role"]

        return redirect("/dashboard")

    return render_html("auth/login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

@app.route("/dashboard")
def dashboard():
    if "id" not in session:
        return redirect("/login")
    if session.get("role") == "HR":
        return render_html("dashboard/admin.html")
    return render_html("dashboard/employee.html")

@app.route("/profile")
def profile():
    if "id" not in session:
        return redirect("/login")
    return render_html("profile/view.html")

@app.route("/profile/edit")
def edit_profile():
    if "id" not in session:
        return redirect("/login")
    return render_html("profile/edit.html")

@app.route("/attendance")
def attendance():
    if "id" not in session:
        return redirect("/login")
    c = db()
    c.execute(
        "INSERT INTO attendance(user_id,date,status) VALUES(?,?,?)",
        (session["id"], str(datetime.date.today()), "Present")
    )
    c.commit()
    c.close()
    if session.get("role") == "HR":
        return render_html("attendance/admin.html")
    return render_html("attendance/employee.html")

@app.route("/leave", methods=["GET","POST"])
def leave():
    if "id" not in session:
        return redirect("/login")

    if request.method == "POST":
        leave_type = request.form.get("type")
        start = request.form.get("start")
        end = request.form.get("end")
        remark = request.form.get("remark")

        if leave_type and start and end:
            c = db()
            c.execute(
                "INSERT INTO leaves(user_id,type,start_date,end_date,remark,status) VALUES(?,?,?,?,?,?)",
                (session["id"], leave_type, start, end, remark, "Pending")
            )
            c.commit()
            c.close()

    if session.get("role") == "HR":
        return render_html("leave/manage.html")
    return render_html("leave/apply.html")

@app.route("/payroll")
def payroll():
    if "id" not in session:
        return redirect("/login")
    if session.get("role") == "HR":
        return render_html("payroll/admin.html")
    return render_html("payroll/employee.html")

if __name__ == "__main__":
    app.run(debug=True)