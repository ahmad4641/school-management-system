from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse
import datetime as dt
import hmac
import hashlib
import json
import os
import secrets
import sqlite3
import sys
import threading
import uuid
import webbrowser


ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
DB_PATH = DATA_DIR / "educore.db"
LOG_PATH = ROOT / "server.log"
PORT = int(os.environ.get("EDUCORE_PORT", os.environ.get("PORT", "8080")))
HOST = "0.0.0.0"
APP_HOST = os.environ.get("EDUCORE_APP_HOST", "eduschool.test")
DISPLAY_URL = f"http://{APP_HOST}:{PORT}/index.html"
TOKEN_TTL_SECONDS = 60 * 60 * 8
TOKENS = {}
APP_TABLES = [
    "audit_logs",
    "staff",
    "library_books",
    "homework",
    "notices",
    "timetable",
    "fee_payments",
    "fee_structure",
    "marks",
    "exams",
    "attendance",
    "subjects",
    "students",
    "classes",
    "school_profile",
    "users",
]


COLLECTIONS = {
    "users": {
        "table": "users",
        "fields": ["name", "email", "password_hash", "role", "phone"],
        "required": ["name", "email", "role", "password"],
        "search": ["name", "email", "role", "phone"],
        "roles": ["super_admin", "admin"],
    },
    "students": {
        "table": "students",
        "fields": [
            "roll_no",
            "name",
            "class_id",
            "parent_id",
            "dob",
            "photo",
            "phone",
            "address",
            "status",
        ],
        "required": ["roll_no", "name", "class_id"],
        "search": ["roll_no", "name", "phone", "address", "status"],
        "roles": ["super_admin", "admin"],
    },
    "classes": {
        "table": "classes",
        "fields": ["name", "section", "year", "teacher_id", "capacity"],
        "required": ["name", "section", "year"],
        "search": ["name", "section", "year"],
        "roles": ["super_admin", "admin"],
    },
    "subjects": {
        "table": "subjects",
        "fields": ["name", "class_id", "teacher_id", "total_marks"],
        "required": ["name", "class_id"],
        "search": ["name"],
        "roles": ["super_admin", "admin"],
    },
    "attendance": {
        "table": "attendance",
        "fields": ["student_id", "class_id", "date", "status", "marked_by"],
        "required": ["student_id", "class_id", "date", "status"],
        "search": ["status", "date"],
        "roles": ["super_admin", "admin", "teacher"],
    },
    "marks": {
        "table": "marks",
        "fields": ["student_id", "subject_id", "exam_type", "marks", "total_marks", "grade"],
        "required": ["student_id", "subject_id", "exam_type"],
        "search": ["exam_type", "grade"],
        "roles": ["super_admin", "admin", "teacher"],
    },
    "fees/structure": {
        "table": "fee_structure",
        "fields": ["class_id", "amount", "type", "due_date"],
        "required": ["class_id", "amount", "type"],
        "search": ["type", "due_date"],
        "roles": ["super_admin", "admin", "accountant"],
    },
    "fees/payments": {
        "table": "fee_payments",
        "fields": ["student_id", "amount", "date", "receipt_no", "status"],
        "required": ["student_id", "amount", "date"],
        "search": ["receipt_no", "status", "date"],
        "roles": ["super_admin", "admin", "accountant"],
    },
    "timetable": {
        "table": "timetable",
        "fields": ["class_id", "subject_id", "day", "time_slot", "room", "teacher_id"],
        "required": ["class_id", "subject_id", "day", "time_slot"],
        "search": ["day", "time_slot", "room"],
        "roles": ["super_admin", "admin"],
    },
    "notices": {
        "table": "notices",
        "fields": ["title", "body", "target_role", "created_by"],
        "required": ["title", "body"],
        "search": ["title", "body", "target_role"],
        "roles": ["super_admin", "admin", "teacher"],
    },
    "homework": {
        "table": "homework",
        "fields": ["subject_id", "class_id", "description", "due_date", "status"],
        "required": ["subject_id", "class_id", "description"],
        "search": ["description", "due_date", "status"],
        "roles": ["super_admin", "admin", "teacher"],
    },
    "exams": {
        "table": "exams",
        "fields": ["name", "class_id", "start_date", "end_date", "status"],
        "required": ["name", "class_id"],
        "search": ["name", "start_date", "end_date", "status"],
        "roles": ["super_admin", "admin"],
    },
    "library/books": {
        "table": "library_books",
        "fields": ["title", "author", "isbn", "available_qty"],
        "required": ["title"],
        "search": ["title", "author", "isbn"],
        "roles": ["super_admin", "admin"],
    },
    "staff": {
        "table": "staff",
        "fields": ["user_id", "name", "designation", "salary", "join_date", "status"],
        "required": ["name", "designation"],
        "search": ["name", "designation", "status", "join_date"],
        "roles": ["super_admin", "admin"],
    },
}


CREATE_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  email TEXT UNIQUE NOT NULL,
  password_hash TEXT NOT NULL,
  role TEXT NOT NULL CHECK(role IN ('super_admin','admin','teacher','parent','student','accountant')),
  phone TEXT,
  created_at TEXT NOT NULL,
  deleted_at TEXT
);

CREATE TABLE IF NOT EXISTS classes (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  section TEXT NOT NULL,
  year TEXT NOT NULL,
  teacher_id TEXT,
  capacity INTEGER DEFAULT 40,
  created_at TEXT NOT NULL,
  deleted_at TEXT,
  FOREIGN KEY (teacher_id) REFERENCES users(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS students (
  id TEXT PRIMARY KEY,
  roll_no TEXT UNIQUE NOT NULL,
  name TEXT NOT NULL,
  class_id TEXT,
  parent_id TEXT,
  dob TEXT,
  photo TEXT,
  phone TEXT,
  address TEXT,
  status TEXT DEFAULT 'active',
  created_at TEXT NOT NULL,
  deleted_at TEXT,
  FOREIGN KEY (class_id) REFERENCES classes(id) ON DELETE SET NULL,
  FOREIGN KEY (parent_id) REFERENCES users(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS subjects (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  class_id TEXT,
  teacher_id TEXT,
  total_marks INTEGER DEFAULT 100,
  created_at TEXT NOT NULL,
  deleted_at TEXT,
  FOREIGN KEY (class_id) REFERENCES classes(id) ON DELETE CASCADE,
  FOREIGN KEY (teacher_id) REFERENCES users(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS attendance (
  id TEXT PRIMARY KEY,
  student_id TEXT,
  class_id TEXT,
  date TEXT NOT NULL,
  status TEXT NOT NULL CHECK(status IN ('present','absent','late','leave')),
  marked_by TEXT,
  created_at TEXT NOT NULL,
  deleted_at TEXT,
  FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
  FOREIGN KEY (class_id) REFERENCES classes(id) ON DELETE CASCADE,
  FOREIGN KEY (marked_by) REFERENCES users(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS exams (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  class_id TEXT,
  start_date TEXT,
  end_date TEXT,
  status TEXT DEFAULT 'scheduled',
  created_at TEXT NOT NULL,
  deleted_at TEXT,
  FOREIGN KEY (class_id) REFERENCES classes(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS marks (
  id TEXT PRIMARY KEY,
  student_id TEXT,
  subject_id TEXT,
  exam_type TEXT NOT NULL,
  marks REAL DEFAULT 0,
  total_marks REAL DEFAULT 100,
  grade TEXT,
  created_at TEXT NOT NULL,
  deleted_at TEXT,
  FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
  FOREIGN KEY (subject_id) REFERENCES subjects(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS fee_structure (
  id TEXT PRIMARY KEY,
  class_id TEXT,
  amount REAL NOT NULL,
  type TEXT NOT NULL,
  due_date TEXT,
  created_at TEXT NOT NULL,
  deleted_at TEXT,
  FOREIGN KEY (class_id) REFERENCES classes(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS fee_payments (
  id TEXT PRIMARY KEY,
  student_id TEXT,
  amount REAL NOT NULL,
  date TEXT NOT NULL,
  receipt_no TEXT UNIQUE NOT NULL,
  status TEXT DEFAULT 'paid',
  created_at TEXT NOT NULL,
  deleted_at TEXT,
  FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS timetable (
  id TEXT PRIMARY KEY,
  class_id TEXT,
  subject_id TEXT,
  day TEXT NOT NULL,
  time_slot TEXT NOT NULL,
  room TEXT,
  teacher_id TEXT,
  created_at TEXT NOT NULL,
  deleted_at TEXT,
  FOREIGN KEY (class_id) REFERENCES classes(id) ON DELETE CASCADE,
  FOREIGN KEY (subject_id) REFERENCES subjects(id) ON DELETE CASCADE,
  FOREIGN KEY (teacher_id) REFERENCES users(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS notices (
  id TEXT PRIMARY KEY,
  title TEXT NOT NULL,
  body TEXT NOT NULL,
  target_role TEXT DEFAULT 'all',
  created_by TEXT,
  created_at TEXT NOT NULL,
  deleted_at TEXT,
  FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS homework (
  id TEXT PRIMARY KEY,
  subject_id TEXT,
  class_id TEXT,
  description TEXT NOT NULL,
  due_date TEXT,
  status TEXT DEFAULT 'active',
  created_at TEXT NOT NULL,
  deleted_at TEXT,
  FOREIGN KEY (subject_id) REFERENCES subjects(id) ON DELETE CASCADE,
  FOREIGN KEY (class_id) REFERENCES classes(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS library_books (
  id TEXT PRIMARY KEY,
  title TEXT NOT NULL,
  author TEXT,
  isbn TEXT,
  available_qty INTEGER DEFAULT 0,
  created_at TEXT NOT NULL,
  deleted_at TEXT
);

CREATE TABLE IF NOT EXISTS staff (
  id TEXT PRIMARY KEY,
  user_id TEXT,
  name TEXT NOT NULL,
  designation TEXT,
  salary REAL DEFAULT 0,
  join_date TEXT,
  status TEXT DEFAULT 'active',
  created_at TEXT NOT NULL,
  deleted_at TEXT,
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS school_profile (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  phone TEXT,
  email TEXT,
  address TEXT,
  tagline TEXT,
  current_session TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_logs (
  id TEXT PRIMARY KEY,
  user_id TEXT,
  action TEXT NOT NULL,
  entity TEXT NOT NULL,
  entity_id TEXT,
  details TEXT,
  created_at TEXT NOT NULL,
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_students_class_id ON students(class_id);
CREATE INDEX IF NOT EXISTS idx_attendance_student_date ON attendance(student_id, date);
CREATE INDEX IF NOT EXISTS idx_attendance_class_date ON attendance(class_id, date);
CREATE INDEX IF NOT EXISTS idx_fee_payments_student_id ON fee_payments(student_id);
CREATE INDEX IF NOT EXISTS idx_marks_student_id ON marks(student_id);
"""


def now():
    return dt.datetime.now().replace(microsecond=0).isoformat()


def today():
    return dt.date.today().isoformat()


def make_id(prefix):
    return f"{prefix}_{uuid.uuid4().hex[:10]}"


def password_hash(password):
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120000)
    return f"pbkdf2_sha256$120000${salt}${digest.hex()}"


def verify_password(password, stored_hash):
    if not stored_hash:
        return False
    if stored_hash.startswith("pbkdf2_sha256$"):
        try:
            _algo, iterations, salt, expected = stored_hash.split("$", 3)
            digest = hashlib.pbkdf2_hmac(
                "sha256",
                password.encode("utf-8"),
                salt.encode("utf-8"),
                int(iterations),
            ).hex()
            return hmac.compare_digest(digest, expected)
        except ValueError:
            return False
    legacy = hashlib.sha256(password.encode("utf-8")).hexdigest()
    return hmac.compare_digest(legacy, stored_hash)


def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def write_log(message):
    try:
        with LOG_PATH.open("a", encoding="utf-8") as log:
            stamp = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            log.write(f"[{stamp}] {message}\n")
    except OSError:
        pass


def init_db():
    DATA_DIR.mkdir(exist_ok=True)
    with connect() as conn:
        conn.executescript(CREATE_SQL)
        count = conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]
        if count == 0:
            seed_database(conn)


def insert_row(conn, table, data):
    keys = list(data.keys())
    placeholders = ", ".join(["?"] * len(keys))
    columns = ", ".join(keys)
    values = [data[key] for key in keys]
    conn.execute(f"INSERT INTO {table} ({columns}) VALUES ({placeholders})", values)


def seed_database(conn):
    ts = now()
    ids = {
        "admin": "usr_admin",
        "principal": "usr_principal",
        "teacher_math": "usr_teacher_math",
        "teacher_eng": "usr_teacher_eng",
        "accountant": "usr_accountant",
        "parent": "usr_parent",
    }

    users = [
        (ids["admin"], "Admin User", "admin@educore.test", "admin", "03000000001"),
        (ids["principal"], "School Principal", "principal@educore.test", "super_admin", "03000000002"),
        (ids["teacher_math"], "Mr. Usman", "usman@educore.test", "teacher", "03000000003"),
        (ids["teacher_eng"], "Miss Sana", "sana@educore.test", "teacher", "03000000004"),
        (ids["accountant"], "Mrs. Farah", "accounts@educore.test", "accountant", "03000000005"),
        (ids["parent"], "Mr. Khan", "parent@educore.test", "parent", "03000000006"),
    ]
    for user_id, name, email, role, phone in users:
        insert_row(
            conn,
            "users",
            {
                "id": user_id,
                "name": name,
                "email": email,
                "password_hash": password_hash("admin123"),
                "role": role,
                "phone": phone,
                "created_at": ts,
            },
        )

    classes = [
        ("cls_1a", "Grade 1", "A", "2026-2027", ids["teacher_eng"], 80),
        ("cls_5a", "Grade 5", "A", "2026-2027", ids["teacher_math"], 90),
        ("cls_8b", "Grade 8", "B", "2026-2027", ids["teacher_eng"], 85),
        ("cls_10a", "Grade 10", "A", "2026-2027", ids["teacher_math"], 75),
    ]
    for row in classes:
        insert_row(
            conn,
            "classes",
            {
                "id": row[0],
                "name": row[1],
                "section": row[2],
                "year": row[3],
                "teacher_id": row[4],
                "capacity": row[5],
                "created_at": ts,
            },
        )

    students = [
        ("std_areeba", "10-A-014", "Areeba Khan", "cls_10a", "2009-05-13", "active"),
        ("std_hassan", "08-B-032", "Hassan Ali", "cls_8b", "2011-01-19", "active"),
        ("std_zoya", "05-A-021", "Zoya Ahmed", "cls_5a", "2014-09-04", "active"),
        ("std_ahmed", "01-A-006", "Ahmed Raza", "cls_1a", "2019-03-23", "active"),
        ("std_maryam", "10-A-018", "Maryam Noor", "cls_10a", "2009-12-10", "active"),
        ("std_bilal", "08-B-041", "Bilal Hussain", "cls_8b", "2011-07-28", "transfer_review"),
    ]
    for student_id, roll_no, name, class_id, dob, status in students:
        insert_row(
            conn,
            "students",
            {
                "id": student_id,
                "roll_no": roll_no,
                "name": name,
                "class_id": class_id,
                "parent_id": ids["parent"],
                "dob": dob,
                "photo": "",
                "phone": "03001234567",
                "address": "Lahore, Punjab, Pakistan",
                "status": status,
                "created_at": ts,
            },
        )

    subjects = [
        ("sub_math_10", "Mathematics", "cls_10a", ids["teacher_math"], 100),
        ("sub_eng_8", "English", "cls_8b", ids["teacher_eng"], 100),
        ("sub_cs_10", "Computer Science", "cls_10a", ids["teacher_math"], 75),
        ("sub_urdu_5", "Urdu", "cls_5a", ids["teacher_eng"], 100),
        ("sub_sci_1", "General Knowledge", "cls_1a", ids["teacher_eng"], 50),
    ]
    for subject in subjects:
        insert_row(
            conn,
            "subjects",
            {
                "id": subject[0],
                "name": subject[1],
                "class_id": subject[2],
                "teacher_id": subject[3],
                "total_marks": subject[4],
                "created_at": ts,
            },
        )

    for day_offset in range(7):
        date = (dt.date.today() - dt.timedelta(days=6 - day_offset)).isoformat()
        for student_id, _roll, _name, class_id, _dob, _status in students:
            status = "present"
            if student_id == "std_bilal" and day_offset in (1, 5):
                status = "absent"
            if student_id == "std_hassan" and day_offset == 3:
                status = "late"
            insert_row(
                conn,
                "attendance",
                {
                    "id": make_id("att"),
                    "student_id": student_id,
                    "class_id": class_id,
                    "date": date,
                    "status": status,
                    "marked_by": ids["teacher_math"] if class_id == "cls_10a" else ids["teacher_eng"],
                    "created_at": ts,
                },
            )

    exams = [
        ("exam_mid_2026", "Mid Term 2026", "cls_10a", "2026-08-10", "2026-08-22", "scheduled"),
        ("exam_month_8", "Monthly Test", "cls_8b", "2026-06-15", "2026-06-20", "draft"),
        ("exam_final_5", "Final Term 2026", "cls_5a", "2026-12-01", "2026-12-15", "scheduled"),
    ]
    for exam in exams:
        insert_row(
            conn,
            "exams",
            {
                "id": exam[0],
                "name": exam[1],
                "class_id": exam[2],
                "start_date": exam[3],
                "end_date": exam[4],
                "status": exam[5],
                "created_at": ts,
            },
        )

    marks = [
        ("std_areeba", "sub_math_10", "Mid Term", 86, 100, "A"),
        ("std_maryam", "sub_math_10", "Mid Term", 91, 100, "A+"),
        ("std_hassan", "sub_eng_8", "Monthly Test", 72, 100, "B"),
        ("std_zoya", "sub_urdu_5", "Final Term", 80, 100, "A"),
    ]
    for mark in marks:
        insert_row(
            conn,
            "marks",
            {
                "id": make_id("mrk"),
                "student_id": mark[0],
                "subject_id": mark[1],
                "exam_type": mark[2],
                "marks": mark[3],
                "total_marks": mark[4],
                "grade": mark[5],
                "created_at": ts,
            },
        )

    for class_id, amount, fee_type, due in [
        ("cls_1a", 12000, "tuition", "2026-06-15"),
        ("cls_5a", 14000, "tuition", "2026-06-15"),
        ("cls_8b", 16500, "tuition", "2026-06-15"),
        ("cls_10a", 18000, "tuition", "2026-06-15"),
        ("cls_10a", 3500, "lab", "2026-06-15"),
    ]:
        insert_row(
            conn,
            "fee_structure",
            {
                "id": make_id("fee"),
                "class_id": class_id,
                "amount": amount,
                "type": fee_type,
                "due_date": due,
                "created_at": ts,
            },
        )

    payments = [
        ("std_areeba", 18000, "R-1001", "paid"),
        ("std_maryam", 21500, "R-1002", "paid"),
        ("std_hassan", 16500, "R-1003", "due"),
        ("std_zoya", 14000, "R-1004", "overdue"),
        ("std_ahmed", 12000, "R-1005", "paid"),
    ]
    for student_id, amount, receipt, status in payments:
        insert_row(
            conn,
            "fee_payments",
            {
                "id": make_id("pay"),
                "student_id": student_id,
                "amount": amount,
                "date": today(),
                "receipt_no": receipt,
                "status": status,
                "created_at": ts,
            },
        )

    timetable_rows = [
        ("cls_10a", "sub_math_10", "Monday", "08:30 - 09:15", "Room 10", ids["teacher_math"]),
        ("cls_8b", "sub_eng_8", "Monday", "09:15 - 10:00", "Room 8", ids["teacher_eng"]),
        ("cls_10a", "sub_cs_10", "Tuesday", "10:20 - 11:05", "Lab 1", ids["teacher_math"]),
        ("cls_5a", "sub_urdu_5", "Wednesday", "08:30 - 09:15", "Room 5", ids["teacher_eng"]),
    ]
    for row in timetable_rows:
        insert_row(
            conn,
            "timetable",
            {
                "id": make_id("tt"),
                "class_id": row[0],
                "subject_id": row[1],
                "day": row[2],
                "time_slot": row[3],
                "room": row[4],
                "teacher_id": row[5],
                "created_at": ts,
            },
        )

    notices = [
        ("Summer Timing", "School timing will be 7:30 AM to 12:30 PM.", "all", ids["admin"]),
        ("Fee Reminder", "Please clear monthly dues before the due date.", "parent", ids["accountant"]),
        ("Math Homework", "Chapter 4 exercise is due tomorrow.", "student", ids["teacher_math"]),
    ]
    for notice in notices:
        insert_row(
            conn,
            "notices",
            {
                "id": make_id("not"),
                "title": notice[0],
                "body": notice[1],
                "target_role": notice[2],
                "created_by": notice[3],
                "created_at": ts,
            },
        )

    homework_rows = [
        ("sub_math_10", "cls_10a", "Solve exercise 4.2 questions 1-10.", "2026-06-13", "active"),
        ("sub_eng_8", "cls_8b", "Write a paragraph on school discipline.", "2026-06-14", "active"),
    ]
    for row in homework_rows:
        insert_row(
            conn,
            "homework",
            {
                "id": make_id("hw"),
                "subject_id": row[0],
                "class_id": row[1],
                "description": row[2],
                "due_date": row[3],
                "status": row[4],
                "created_at": ts,
            },
        )

    books = [
        ("English Grammar", "Wren and Martin", "9780000000011", 24),
        ("Physics IX", "Punjab Board", "9780000000028", 12),
        ("Computer Basics", "NCC", "9780000000035", 42),
    ]
    for title, author, isbn, qty in books:
        insert_row(
            conn,
            "library_books",
            {
                "id": make_id("book"),
                "title": title,
                "author": author,
                "isbn": isbn,
                "available_qty": qty,
                "created_at": ts,
            },
        )

    staff_rows = [
        (ids["teacher_eng"], "Miss Sana", "Senior Teacher", 75000, "2021-04-01", "active"),
        (ids["teacher_math"], "Mr. Usman", "Class Teacher", 82000, "2020-08-15", "active"),
        (ids["accountant"], "Mrs. Farah", "Accountant", 68000, "2022-01-10", "active"),
    ]
    for row in staff_rows:
        insert_row(
            conn,
            "staff",
            {
                "id": make_id("stf"),
                "user_id": row[0],
                "name": row[1],
                "designation": row[2],
                "salary": row[3],
                "join_date": row[4],
                "status": row[5],
                "created_at": ts,
            },
        )

    insert_row(
        conn,
        "school_profile",
        {
            "id": "school_default",
            "name": "EduCore School",
            "phone": "",
            "email": "",
            "address": "Lahore, Punjab, Pakistan",
            "tagline": "Excellence in Education",
            "current_session": "2026-2027",
            "created_at": ts,
            "updated_at": ts,
        },
    )
    conn.commit()


def row_to_dict(row):
    return {key: row[key] for key in row.keys()}


def json_response(handler, payload, status=200):
    body = json.dumps(payload, ensure_ascii=True).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Access-Control-Allow-Origin", "*")
    handler.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
    handler.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
    handler.end_headers()
    handler.wfile.write(body)


def success(handler, data=None, message="Operation successful", status=200):
    json_response(handler, {"success": True, "data": data, "message": message}, status)


def failure(handler, message, code=400):
    json_response(handler, {"success": False, "error": message, "code": code}, code)


def read_json(handler):
    length = int(handler.headers.get("Content-Length", "0"))
    if length == 0:
        return {}
    raw = handler.rfile.read(length).decode("utf-8")
    if not raw:
        return {}
    return json.loads(raw)


def require_auth(handler):
    auth = handler.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        token = auth.split(" ", 1)[1]
        session = TOKENS.get(token)
        if not session:
            return None
        if session["expires_at"] < dt.datetime.now():
            TOKENS.pop(token, None)
            return None
        session["expires_at"] = dt.datetime.now() + dt.timedelta(seconds=TOKEN_TTL_SECONDS)
        return session["user"]
    return None


def can_write(user, key):
    if not user:
        return False
    allowed_roles = COLLECTIONS.get(key, {}).get("roles", ["super_admin", "admin"])
    return user.get("role") in allowed_roles


def parse_list_params(handler):
    query = parse_qs(urlparse(handler.path).query)
    page = safe_int(query.get("page", ["1"])[0], 1, 1, 100000)
    limit = safe_int(query.get("limit", ["50"])[0], 50, 1, 250)
    search = str(query.get("q", [""])[0]).strip()
    return {"page": page, "limit": limit, "search": search}


def safe_int(value, default, minimum, maximum):
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return default
    return max(minimum, min(maximum, parsed))


def get_collection_key(parts):
    if not parts:
        return None, None
    if parts[0] == "fees" and len(parts) >= 2:
        return f"fees/{parts[1]}", parts[2] if len(parts) >= 3 else None
    if parts[0] == "library" and len(parts) >= 2:
        return f"library/{parts[1]}", parts[2] if len(parts) >= 3 else None
    return parts[0], parts[1] if len(parts) >= 2 else None


def build_where(meta, params):
    fields = meta.get("search", [])
    clauses = ["deleted_at IS NULL"]
    values = []
    search = params.get("search", "")
    if search and fields:
        search_clauses = [f"LOWER(COALESCE({field}, '')) LIKE ?" for field in fields]
        clauses.append(f"({' OR '.join(search_clauses)})")
        values.extend([f"%{search.lower()}%"] * len(search_clauses))
    return " AND ".join(clauses), values


def list_collection(key, params=None):
    meta = COLLECTIONS[key]
    table = meta["table"]
    params = params or {"page": 1, "limit": 50, "search": ""}
    limit = params["limit"]
    offset = (params["page"] - 1) * limit
    where_clause, values = build_where(meta, params)
    with connect() as conn:
        total = conn.execute(
            f"SELECT COUNT(*) AS c FROM {table} WHERE {where_clause}", values
        ).fetchone()["c"]
        rows = conn.execute(
            f"SELECT * FROM {table} WHERE {where_clause} ORDER BY created_at DESC LIMIT ? OFFSET ?",
            [*values, limit, offset],
        ).fetchall()
        return {
            "items": [row_to_dict(row) for row in rows],
            "meta": {
                "page": params["page"],
                "limit": limit,
                "total": total,
                "pages": (total + limit - 1) // limit if limit else 1,
                "search": params.get("search", ""),
            },
        }


def get_item(key, item_id):
    meta = COLLECTIONS[key]
    table = meta["table"]
    with connect() as conn:
        row = conn.execute(
            f"SELECT * FROM {table} WHERE id = ? AND deleted_at IS NULL", (item_id,)
        ).fetchone()
        return row_to_dict(row) if row else None


def validate_payload(key, payload, partial=False):
    meta = COLLECTIONS[key]
    allowed_fields = set(meta["fields"] + ["id", "password"])
    unknown = sorted([field for field in payload.keys() if field not in allowed_fields])
    if unknown:
        return f"Unknown field(s): {', '.join(unknown)}"
    if not partial:
        missing = [
            field
            for field in meta.get("required", [])
            if payload.get(field) in (None, "")
        ]
        if missing:
            return f"Required field(s): {', '.join(missing)}"

    enum_rules = {
        "users": {"role": ["super_admin", "admin", "teacher", "parent", "student", "accountant"]},
        "attendance": {"status": ["present", "absent", "late", "leave"]},
        "fees/payments": {"status": ["paid", "due", "overdue", "partial"]},
        "notices": {"target_role": ["all", "super_admin", "admin", "teacher", "parent", "student", "accountant"]},
    }
    for field, allowed in enum_rules.get(key, {}).items():
        if field in payload and payload[field] not in allowed:
            return f"{field} must be one of: {', '.join(allowed)}"

    numeric_fields = ["amount", "salary", "capacity", "total_marks", "marks", "available_qty"]
    for field in numeric_fields:
        if field in payload and payload[field] not in (None, ""):
            try:
                float(payload[field])
            except (TypeError, ValueError):
                return f"{field} must be a number"
    return None


def normalize_payload(key, payload):
    normalized = dict(payload)
    for field in ["email", "role", "status", "target_role", "type"]:
        if field in normalized and isinstance(normalized[field], str):
            normalized[field] = normalized[field].strip().lower()
    for field in ["name", "title", "body", "roll_no", "section", "year", "phone", "address"]:
        if field in normalized and isinstance(normalized[field], str):
            normalized[field] = normalized[field].strip()
    for field in ["amount", "salary", "marks", "total_marks"]:
        if field in normalized and normalized[field] not in (None, ""):
            normalized[field] = float(normalized[field])
    for field in ["capacity", "available_qty"]:
        if field in normalized and normalized[field] not in (None, ""):
            normalized[field] = int(float(normalized[field]))
    return normalized


def create_item(key, payload, user=None):
    payload = normalize_payload(key, payload)
    error = validate_payload(key, payload)
    if error:
        raise ValueError(error)
    meta = COLLECTIONS[key]
    table = meta["table"]
    fields = meta["fields"]
    prefix = table[:3]
    item = {field: payload.get(field) for field in fields if field in payload}
    item["id"] = payload.get("id") or make_id(prefix)
    item["created_at"] = now()
    if table == "users" and "password" in payload:
        item["password_hash"] = password_hash(payload["password"])
    if table == "fee_payments" and not item.get("receipt_no"):
        item["receipt_no"] = f"R-{secrets.randbelow(9000) + 1000}"
    with connect() as conn:
        insert_row(conn, table, item)
        audit(conn, user, "create", table, item["id"], item)
        conn.commit()
    return get_item(key, item["id"])


def update_item(key, item_id, payload, user=None):
    payload = normalize_payload(key, payload)
    error = validate_payload(key, payload, partial=True)
    if error:
        raise ValueError(error)
    meta = COLLECTIONS[key]
    table = meta["table"]
    fields = [field for field in meta["fields"] if field in payload]
    if not fields:
        return get_item(key, item_id)
    values = [payload[field] for field in fields]
    set_clause = ", ".join([f"{field} = ?" for field in fields])
    with connect() as conn:
        conn.execute(f"UPDATE {table} SET {set_clause} WHERE id = ?", [*values, item_id])
        audit(conn, user, "update", table, item_id, payload)
        conn.commit()
    return get_item(key, item_id)


def delete_item(key, item_id, user=None):
    meta = COLLECTIONS[key]
    table = meta["table"]
    with connect() as conn:
        conn.execute(f"UPDATE {table} SET deleted_at = ? WHERE id = ?", (now(), item_id))
        audit(conn, user, "delete", table, item_id, {})
        conn.commit()


def audit(conn, user, action, entity, entity_id, details):
    conn.execute(
        """
        INSERT INTO audit_logs (id, user_id, action, entity, entity_id, details, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            make_id("log"),
            user["id"] if user else None,
            action,
            entity,
            entity_id,
            json.dumps(details, ensure_ascii=True),
            now(),
        ),
    )


def dashboard_data():
    with connect() as conn:
        students = conn.execute(
            "SELECT COUNT(*) AS c FROM students WHERE deleted_at IS NULL"
        ).fetchone()["c"]
        staff = conn.execute("SELECT COUNT(*) AS c FROM staff WHERE deleted_at IS NULL").fetchone()[
            "c"
        ]
        classes = conn.execute(
            "SELECT COUNT(*) AS c FROM classes WHERE deleted_at IS NULL"
        ).fetchone()["c"]
        users = conn.execute("SELECT COUNT(*) AS c FROM users WHERE deleted_at IS NULL").fetchone()[
            "c"
        ]
        attendance_total = conn.execute(
            "SELECT COUNT(*) AS c FROM attendance WHERE deleted_at IS NULL"
        ).fetchone()["c"]
        present_total = conn.execute(
            """
            SELECT COUNT(*) AS c FROM attendance
            WHERE deleted_at IS NULL AND status IN ('present', 'late')
            """
        ).fetchone()["c"]
        attendance_rate = round((present_total / attendance_total) * 100, 1) if attendance_total else 0
        collected = conn.execute(
            """
            SELECT COALESCE(SUM(amount), 0) AS total FROM fee_payments
            WHERE deleted_at IS NULL AND status = 'paid'
            """
        ).fetchone()["total"]
        due = conn.execute(
            """
            SELECT COALESCE(SUM(amount), 0) AS total FROM fee_payments
            WHERE deleted_at IS NULL AND status != 'paid'
            """
        ).fetchone()["total"]
        open_alerts = conn.execute(
            """
            SELECT COUNT(*) AS c FROM attendance
            WHERE deleted_at IS NULL AND status = 'absent'
            """
        ).fetchone()["c"]
        trend_rows = conn.execute(
            """
            SELECT date,
                   SUM(CASE WHEN status IN ('present', 'late') THEN 1 ELSE 0 END) AS present,
                   COUNT(*) AS total
            FROM attendance
            WHERE deleted_at IS NULL
            GROUP BY date
            ORDER BY date ASC
            LIMIT 7
            """
        ).fetchall()
        trend = [
            {
                "label": dt.date.fromisoformat(row["date"]).strftime("%a"),
                "value": round((row["present"] / row["total"]) * 100) if row["total"] else 0,
            }
            for row in trend_rows
        ]
        recent_notices = conn.execute(
            "SELECT * FROM notices WHERE deleted_at IS NULL ORDER BY created_at DESC LIMIT 4"
        ).fetchall()
        today_items = [
            {"title": "Attendance Sync", "copy": f"{classes} classes active", "status": "Complete"},
            {"title": "Fee Receipts", "copy": f"Rs {int(collected):,} collected", "status": "Active"},
            {"title": "Exam Setup", "copy": "Mid Term schedule draft", "status": "Review"},
            {"title": "SMS Alerts", "copy": f"{open_alerts} absence alerts queued", "status": "Pending"},
        ]
        return {
            "stats": {
                "students": students,
                "staff": staff,
                "classes": classes,
                "users": users,
                "attendanceRate": attendance_rate,
                "feeCollected": collected,
                "feeDue": due,
                "openAlerts": open_alerts,
            },
            "trend": trend,
            "today": today_items,
            "notices": [row_to_dict(row) for row in recent_notices],
        }


def attendance_report():
    with connect() as conn:
        rows = conn.execute(
            """
            SELECT c.name || ' ' || c.section AS class_name,
                   a.status,
                   COUNT(*) AS total
            FROM attendance a
            LEFT JOIN classes c ON c.id = a.class_id
            WHERE a.deleted_at IS NULL
            GROUP BY class_name, a.status
            ORDER BY class_name
            """
        ).fetchall()
        return [row_to_dict(row) for row in rows]


def fee_report():
    with connect() as conn:
        rows = conn.execute(
            """
            SELECT fp.status, COUNT(*) AS receipts, COALESCE(SUM(fp.amount), 0) AS amount
            FROM fee_payments fp
            WHERE fp.deleted_at IS NULL
            GROUP BY fp.status
            """
        ).fetchall()
        return [row_to_dict(row) for row in rows]


def school_profile():
    with connect() as conn:
        row = conn.execute("SELECT * FROM school_profile LIMIT 1").fetchone()
        return row_to_dict(row) if row else None


def update_school_profile(payload):
    allowed = ["name", "phone", "email", "address", "tagline", "current_session"]
    fields = [field for field in allowed if field in payload]
    if not fields:
        return school_profile()
    values = [payload[field] for field in fields]
    set_clause = ", ".join([f"{field} = ?" for field in fields])
    with connect() as conn:
        conn.execute(
            f"UPDATE school_profile SET {set_clause}, updated_at = ? WHERE id = ?",
            [*values, now(), "school_default"],
        )
        conn.commit()
    return school_profile()


def reset_seed():
    DATA_DIR.mkdir(exist_ok=True)
    with connect() as conn:
        conn.execute("PRAGMA foreign_keys = OFF")
        for table in APP_TABLES:
            conn.execute(f"DROP TABLE IF EXISTS {table}")
        conn.commit()
        conn.execute("PRAGMA foreign_keys = ON")
        conn.executescript(CREATE_SQL)
        seed_database(conn)
    return {"database": str(DB_PATH), "seeded": True}


class EduCoreHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        write_log(f"{self.address_string()} {format % args}")

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.end_headers()

    def do_GET(self):
        if self.api_request():
            self.handle_api("GET")
            return
        if urlparse(self.path).path == "/":
            self.path = "/index.html"
        super().do_GET()

    def do_POST(self):
        if self.api_request():
            self.handle_api("POST")
            return
        failure(self, "Unsupported route", 404)

    def do_PUT(self):
        if self.api_request():
            self.handle_api("PUT")
            return
        failure(self, "Unsupported route", 404)

    def do_DELETE(self):
        if self.api_request():
            self.handle_api("DELETE")
            return
        failure(self, "Unsupported route", 404)

    def api_request(self):
        return urlparse(self.path).path.startswith("/api/v1")

    def handle_api(self, method):
        try:
            path = urlparse(self.path).path
            parts = [part for part in path.replace("/api/v1", "", 1).split("/") if part]

            if not parts:
                success(self, {"name": "EduCore SMS API", "version": "1.0"})
                return

            if parts == ["health"]:
                success(self, {"status": "ok", "database": DB_PATH.exists(), "time": now()})
                return

            if parts == ["auth", "login"] and method == "POST":
                payload = read_json(self)
                email = payload.get("email", "")
                password = payload.get("password", "")
                with connect() as conn:
                    row = conn.execute(
                        """
                        SELECT id, name, email, role, phone, password_hash FROM users
                        WHERE email = ? AND deleted_at IS NULL
                        """,
                        (email,),
                    ).fetchone()
                if not row or not verify_password(password, row["password_hash"]):
                    failure(self, "Invalid email or password", 401)
                    return
                token = secrets.token_urlsafe(24)
                user = row_to_dict(row)
                user.pop("password_hash", None)
                TOKENS[token] = {
                    "user": user,
                    "expires_at": dt.datetime.now() + dt.timedelta(seconds=TOKEN_TTL_SECONDS),
                }
                success(
                    self,
                    {
                        "token": token,
                        "expiresIn": TOKEN_TTL_SECONDS,
                        "user": user,
                    },
                    "Login successful",
                )
                return

            if parts == ["auth", "logout"] and method == "POST":
                auth = self.headers.get("Authorization", "")
                if auth.startswith("Bearer "):
                    TOKENS.pop(auth.split(" ", 1)[1], None)
                success(self, {}, "Logout successful")
                return

            if parts == ["seed"] and method == "POST":
                success(self, reset_seed(), "Dummy data restored")
                return

            if parts == ["dashboard"] and method == "GET":
                success(self, dashboard_data())
                return

            if parts == ["school-profile"]:
                if method == "GET":
                    success(self, school_profile())
                    return
                if method == "PUT":
                    success(self, update_school_profile(read_json(self)), "School profile updated")
                    return

            if parts == ["reports", "attendance"] and method == "GET":
                success(self, attendance_report())
                return

            if parts == ["reports", "fee-collection"] and method == "GET":
                success(self, fee_report())
                return

            if parts == ["fees", "defaulters"] and method == "GET":
                with connect() as conn:
                    rows = conn.execute(
                        """
                        SELECT fp.*, s.name AS student_name, s.roll_no
                        FROM fee_payments fp
                        LEFT JOIN students s ON s.id = fp.student_id
                        WHERE fp.deleted_at IS NULL AND fp.status != 'paid'
                        ORDER BY fp.date DESC
                        """
                    ).fetchall()
                success(self, [row_to_dict(row) for row in rows])
                return

            key, item_id = get_collection_key(parts)
            if key in COLLECTIONS:
                user = require_auth(self)
                if method == "GET" and item_id:
                    item = get_item(key, item_id)
                    success(self, item) if item else failure(self, "Record not found", 404)
                    return
                if method == "GET":
                    success(self, list_collection(key, parse_list_params(self)))
                    return
                if method == "POST":
                    if not can_write(user, key):
                        failure(self, "Login required or role not allowed", 403)
                        return
                    success(self, create_item(key, read_json(self), user), "Record created", 201)
                    return
                if method == "PUT" and item_id:
                    if not can_write(user, key):
                        failure(self, "Login required or role not allowed", 403)
                        return
                    success(self, update_item(key, item_id, read_json(self), user), "Record updated")
                    return
                if method == "DELETE" and item_id:
                    if not can_write(user, key):
                        failure(self, "Login required or role not allowed", 403)
                        return
                    delete_item(key, item_id, user)
                    success(self, {}, "Record deleted")
                    return

            failure(self, "API route not found", 404)
        except json.JSONDecodeError:
            failure(self, "Invalid JSON body", 400)
        except ValueError as exc:
            failure(self, str(exc), 422)
        except sqlite3.IntegrityError as exc:
            failure(self, f"Database constraint failed: {exc}", 409)
        except Exception as exc:
            write_log(f"API error: {exc}")
            failure(self, f"Server error: {exc}", 500)


def main():
    os.chdir(ROOT)
    init_db()
    write_log(f"EduCore SMS server starting at {DISPLAY_URL}")
    print("")
    print("EduCore SMS is running.")
    print(f"Open this URL: {DISPLAY_URL}")
    print("")
    print("Keep this window open while using the app.")
    print("Press CTRL+C or close this window to stop the server.")
    print("")
    try:
        server = ThreadingHTTPServer((HOST, PORT), EduCoreHandler)
        if os.environ.get("OPEN_BROWSER") == "1":
            threading.Timer(1.0, lambda: webbrowser.open(DISPLAY_URL)).start()
        server.serve_forever()
    except OSError as exc:
        if "address already in use" in str(exc).lower() or getattr(exc, "winerror", None) == 10048:
            write_log(f"Port {PORT} already in use. Opening existing app at {DISPLAY_URL}")
            print(f"Port {PORT} is already running. Opening {DISPLAY_URL}")
            webbrowser.open(DISPLAY_URL)
            return
        write_log(f"Server stopped: {exc}")
        print(f"Server stopped: {exc}")
        sys.exit(1)
    except Exception as exc:
        write_log(f"Server stopped: {exc}")
        print(f"Server stopped: {exc}")
        sys.exit(1)


if __name__ == "__main__":
    main()
