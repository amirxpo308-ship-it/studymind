
from flask import Flask, render_template, request, jsonify
import uuid
import json
import os
import time
import jdatetime
import requests
from datetime import datetime, date, timedelta
from progress import save_progress
import game
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
from flask import session, redirect, url_for
from functools import wraps
app = Flask(__name__)
# Login Required Decorator

def login_required(route_function):
    @wraps(route_function)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect("/login")

        return route_function(*args, **kwargs)

    return wrapper
# Security configuration
app.secret_key = os.environ.get("STUDYMIND_SECRET_KEY")
# Session security settings
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=False,
    PERMANENT_SESSION_LIFETIME=timedelta(days=7)
)
if not app.secret_key:
    raise RuntimeError(
        "STUDYMIND_SECRET_KEY environment variable is not set!"
    )

# User Database
DATABASE_FILE = "users.db"

def init_db():
    with sqlite3.connect(DATABASE_FILE) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL COLLATE NOCASE UNIQUE,
                email TEXT NOT NULL COLLATE NOCASE UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS ai_conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_ai_conversations_user
            ON ai_conversations(user_id, id)
        """)

        # Add personal profile fields
        existing_columns = {
            row[1] for row in conn.execute(
                "PRAGMA table_info(users)"
            ).fetchall()
        }

        new_columns = {
            "full_name": "TEXT NOT NULL DEFAULT ''",
            "grade": "TEXT NOT NULL DEFAULT ''",
            "school": "TEXT NOT NULL DEFAULT ''",
            "bio": "TEXT NOT NULL DEFAULT ''",
            "language": "TEXT NOT NULL DEFAULT 'fa'",
            "theme": "TEXT NOT NULL DEFAULT 'dark'",
            "daily_goal": "INTEGER NOT NULL DEFAULT 60",
            "favorite_subjects": "TEXT NOT NULL DEFAULT '[]'",
            "avatar_filename": "TEXT NOT NULL DEFAULT ''"
        }

        for column, definition in new_columns.items():
            if column not in existing_columns:
                conn.execute(
                    f"ALTER TABLE users ADD COLUMN {column} {definition}"
                )

        conn.commit()


# User Registration API

@app.route("/api/register", methods=["POST"])
def register():
    data = request.get_json() or {}

    username = data.get("username", "").strip()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not username or not email or not password:
        return jsonify({"error": "Please fill in all fields."}), 400

    if len(username) < 3 or len(username) > 30:
        return jsonify({"error": "Username must be 3 to 30 characters."}), 400

    if len(password) < 8 or len(password) > 128:
        return jsonify({"error": "Password must be 8 to 128 characters."}), 400

    if len(email) > 254 or "@" not in email:
        return jsonify({"error": "Please enter a valid email."}), 400

    password_hash = generate_password_hash(password)

    try:
        with sqlite3.connect(DATABASE_FILE) as conn:
            conn.execute("""
                INSERT INTO users
                (username, email, password_hash, created_at)
                VALUES (?, ?, ?, ?)
            """, (
                username,
                email,
                password_hash,
                datetime.now().isoformat()
            ))

        return jsonify({
            "message": "Account created successfully!"
        }), 201

    except sqlite3.IntegrityError:
        return jsonify({
            "error": "Username or email already exists."
        }), 409

# User Login API
def get_user_ai_history(user_id):
    with sqlite3.connect(DATABASE_FILE) as conn:
        conn.row_factory = sqlite3.Row

        rows = conn.execute("""
            SELECT role, content
            FROM ai_conversations
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT 20
        """, (user_id,)).fetchall()

    return [
        {"role": row["role"], "content": row["content"]}
        for row in reversed(rows)
    ]


def save_user_ai_message(user_id, role, content):
    with sqlite3.connect(DATABASE_FILE) as conn:
        conn.execute("""
            INSERT INTO ai_conversations (
                user_id, role, content, created_at
            )
            VALUES (?, ?, ?, ?)
        """, (
            user_id,
            role,
            content,
            datetime.now().isoformat()
        ))
@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json() or {}

    username = data.get("username", "").strip()
    password = data.get("password", "")

    if not username or not password:
        return jsonify({"error": "Please enter username and password."}), 400

    with sqlite3.connect(DATABASE_FILE) as conn:
        conn.row_factory = sqlite3.Row

        user = conn.execute("""
            SELECT * FROM users
            WHERE username = ? OR email = ?
        """, (username, username)).fetchone()

    if user is None or not check_password_hash(
        user["password_hash"], password
    ):
        return jsonify({"error": "Invalid username or password."}), 401

    session.clear()
    session["user_id"] = user["id"]
    session["username"] = user["username"]
    session.permanent = True

    return jsonify({
        "message": "Login successful!",
        "username": user["username"]
    }), 200

# User Logout API

@app.route("/api/logout", methods=["POST"])
def logout():
    session.clear()

    return jsonify({
        "message": "Logged out successfully."
    }), 200

# StudyMind AI Memory

MEMORY_FILE = "ai_memory.json"


def load_ai_memory():
    if not os.path.exists(MEMORY_FILE):
        return {"conversations": []}

    try:
        with open(MEMORY_FILE, "r", encoding="utf-8") as file:
            return json.load(file)
    except (json.JSONDecodeError, OSError):
        return {"conversations": []}


def save_ai_memory(memory):
    with open(MEMORY_FILE, "w", encoding="utf-8") as file:
        json.dump(memory, file, ensure_ascii=False, indent=4)

# =====================================
# Study Rooms: Data
# =====================================

rooms_file = "rooms_data.json"


def load_data():
    if os.path.exists(rooms_file):
        with open(rooms_file, "r", encoding="utf-8") as file:
            data = json.load(file)
            return data.get("rooms", {}), data.get("messages", {})
    return {}, {}


def save_data():
    with open(rooms_file, "w", encoding="utf-8") as file:
        json.dump({
            "rooms": rooms,
            "messages": messages
        }, file, ensure_ascii=False, indent=4)


rooms, messages = load_data()


# =====================================
# Study Timers: Data
# =====================================

timer_file = "study_timers.json"


def load_timers():
    if os.path.exists(timer_file):
        with open(timer_file, "r", encoding="utf-8") as file:
            return json.load(file)
    return {}


def save_timers():
    with open(timer_file, "w", encoding="utf-8") as file:
        json.dump(timers, file, ensure_ascii=False, indent=4)


timers = load_timers()


# =====================================
# Quiz Competition Rooms: Data
# =====================================

quiz_rooms_file = "quiz_rooms.json"


def load_quiz_rooms():
    if os.path.exists(quiz_rooms_file):
        with open(quiz_rooms_file, "r", encoding="utf-8") as file:
            data = json.load(file)
            return data.get("rooms", {})
    return {}


def save_quiz_rooms():
    with open(quiz_rooms_file, "w", encoding="utf-8") as file:
        json.dump(
            {"rooms": quiz_rooms},
            file,
            ensure_ascii=False,
            indent=4
        )


quiz_rooms = load_quiz_rooms()


# =====================================
# Main Pages
# =====================================
@app.route("/")
def home():
    return render_template("index.html")


@app.route("/rooms")
def study_rooms():
    return render_template("rooms.html")


@app.route("/quiz")
def quiz():
    return render_template("quiz.html")


@app.route("/quiz/room/<room_id>")
def quiz_room_page(room_id):
    return render_template(
        "quiz_room.html",
        room_id=room_id
    )


@app.route("/games")
def games():
    return render_template("games.html")


@app.route("/planner")
def planner_page():
    return render_template("planner.html")

@app.route("/stats")
def stats_page():
    return render_template("stats.html")
@app.route("/dashboard")
def dashboard_page():
    if "user_id" not in session:
        return redirect("/login")

    return render_template(
        "dashboard.html",
        username=session.get("username")
    )
# =====================================
# Quiz Competition: Create Room
# =====================================

@app.route("/api/quiz/rooms", methods=["POST"])
def create_quiz_room():
    data = request.get_json() or {}

    username = data.get("username", "").strip()
    category = data.get("category", "").strip()
    grade = str(data.get("grade", "")).strip()
    room_name = data.get("name", "").strip()

    if not username:
        return jsonify({
            "error": "Please enter your username."
        }), 400

    if category not in ["general", "grade"]:
        return jsonify({
            "error": "Invalid quiz category."
        }), 400

    if category == "grade" and not grade:
        return jsonify({
            "error": "Please select your grade."
        }), 400

    room_id = str(uuid.uuid4())[:6].upper()

    quiz_rooms[room_id] = {
        "id": room_id,
        "name": room_name or "StudyMind Quiz",
        "category": category,
        "grade": grade if category == "grade" else None,
        "host": username,
        "players": [username],
        "status": "waiting",
        "questions": [],
        "current_question": 0,
        "answers": {},
        "scores": {
            username: 0
        }
    }

    save_quiz_rooms()

    return jsonify({
        "message": "Quiz room created successfully!",
        "room": quiz_rooms[room_id]
    })


# =====================================
# Quiz Competition: List Rooms
# =====================================

@app.route("/api/quiz/rooms", methods=["GET"])
def get_quiz_rooms():
    available_rooms = []

    for room in quiz_rooms.values():
        if room["status"] == "waiting":
            available_rooms.append({
                "id": room["id"],
                "name": room["name"],
                "category": room["category"],
                "grade": room["grade"],
                "host": room["host"],
                "players": len(room["players"])
            })

    return jsonify(available_rooms)


# =====================================
# Quiz Competition: Join Room
# =====================================

@app.route("/api/quiz/rooms/join", methods=["POST"])
def join_quiz_room():
    data = request.get_json() or {}

    room_id = data.get("room_id", "").strip().upper()
    username = data.get("username", "").strip()

    if not room_id or not username:
        return jsonify({
            "error": "Room code and username are required."
        }), 400

    room = quiz_rooms.get(room_id)

    if not room:
        return jsonify({
            "error": "Quiz room not found."
        }), 404

    if room["status"] != "waiting":
        return jsonify({
            "error": "This competition has already started."
        }), 400

    if username not in room["players"]:
        room["players"].append(username)
        room["scores"][username] = 0

    save_quiz_rooms()

    return jsonify({
        "message": "You joined the competition!",
        "room": room,
        "players": room["players"]
    })


# =====================================
# Quiz Competition: Get Room
# =====================================

@app.route("/api/quiz/rooms/<room_id>", methods=["GET"])
def get_quiz_room(room_id):
    room = quiz_rooms.get(room_id)

    if not room:
        return jsonify({
            "error": "Room not found"
        }), 404

    return jsonify({
        "id": room["id"],
        "name": room["name"],
        "category": room["category"],
        "grade": room.get("grade"),
        "host": room["host"],
        "players": room["players"],
        "status": room["status"],
        "scores": room["scores"]
    })


# =====================================
# Quiz Competition: Start
# =====================================

@app.route("/api/quiz/rooms/<room_id>/start", methods=["POST"])
def start_quiz_room(room_id):
    room = quiz_rooms.get(room_id)

    if not room:
        return jsonify({
            "error": "Room not found"
        }), 404

    data = request.get_json() or {}
    username = data.get("username", "").strip()

    if username != room["host"]:
        return jsonify({
            "error": "Only the host can start the competition"
        }), 403

    if room["status"] != "waiting":
        return jsonify({
            "error": "Competition has already started"
        }), 400

    room["status"] = "playing"
    save_quiz_rooms()

    return jsonify({
        "message": "Competition started!",
        "status": room["status"]
    })


# =====================================
# Study Rooms: Create Room
# =====================================

@app.route("/api/rooms", methods=["POST"])
def create_room():
    data = request.get_json() or {}

    name = data.get("name", "").strip()
    username = data.get("username", "").strip()
    room_type = data.get("type", "public")

    if not name or not username:
        return jsonify({
            "error": "Please enter your room name and username."
        }), 400

    if room_type not in ["public", "private"]:
        return jsonify({
            "error": "Invalid room type."
        }), 400

    room_id = str(uuid.uuid4())[:6].upper()

    rooms[room_id] = {
        "id": room_id,
        "name": name,
        "type": room_type,
        "members": [username]
    }

    save_data()

    return jsonify({
        "message": "Room created successfully!",
        "room": rooms[room_id]
    })


# =====================================
# Study Rooms: List Public Rooms
# =====================================

@app.route("/api/rooms", methods=["GET"])
def get_rooms():
    public_rooms = [
        {
            "id": room["id"],
            "name": room["name"],
            "members": len(room["members"]),
            "member_names": room["members"]
        }
        for room in rooms.values()
        if room["type"] == "public"
    ]

    return jsonify(public_rooms)


# =====================================
# Study Rooms: User's Previous Rooms
# =====================================

@app.route("/api/my-rooms/<username>", methods=["GET"])
def get_my_rooms(username):
    user_rooms = []

    for room in rooms.values():
        if username in room["members"]:
            user_rooms.append({
                "id": room["id"],
                "name": room["name"],
                "type": room["type"],
                "members": len(room["members"])
            })

    return jsonify(user_rooms)


# =====================================
# Study Rooms: Join Room
# =====================================

@app.route("/api/rooms/join", methods=["POST"])
def join_room():
    data = request.get_json() or {}

    room_id = data.get("room_id", "").strip().upper()
    username = data.get("username", "").strip()

    room = rooms.get(room_id)

    if not room:
        return jsonify({
            "error": "Room not found."
        }), 404

    if not username:
        return jsonify({
            "error": "Please enter your username."
        }), 400

    if username not in room["members"]:
        room["members"].append(username)

    save_data()

    return jsonify({
        "message": "You joined the room!",
        "room": room,
        "members": room["members"],
        "member_count": len(room["members"])
    })


# =====================================
# Study Timer: Start
# =====================================

@app.route("/api/rooms/<room_id>/timer/start", methods=["POST"])
def start_timer(room_id):
    data = request.get_json() or {}
    username = data.get("username", "").strip()

    if room_id not in rooms:
        return jsonify({
            "error": "Room not found."
        }), 404

    if username not in rooms[room_id]["members"]:
        return jsonify({
            "error": "You are not a room member."
        }), 403

    key = room_id + "_" + username

    if key not in timers:
        timers[key] = {
            "total": 0,
            "started_at": None
        }

    if timers[key]["started_at"] is None:
        timers[key]["started_at"] = time.time()

    save_timers()

    return jsonify({
        "message": "Timer started!"
    })


# =====================================
# Study Timer: Stop
# =====================================

@app.route("/api/rooms/<room_id>/timer/stop", methods=["POST"])
def stop_timer(room_id):
    data = request.get_json() or {}
    username = data.get("username", "").strip()

    if room_id not in rooms:
        return jsonify({
            "error": "Room not found."
        }), 404

    if username not in rooms[room_id]["members"]:
        return jsonify({
            "error": "You are not a room member."
        }), 403

    key = room_id + "_" + username

    if key not in timers or timers[key]["started_at"] is None:
        return jsonify({
            "error": "Timer is not running."
        }), 400

    elapsed = time.time() - timers[key]["started_at"]

    timers[key]["total"] += elapsed
    timers[key]["started_at"] = None

    save_timers()

    return jsonify({
        "message": "Timer stopped!"
    })


# =====================================
# Study Timer: Get All Room Timers
# =====================================

@app.route("/api/rooms/<room_id>/timers", methods=["GET"])
def get_timers(room_id):
    if room_id not in rooms:
        return jsonify({
            "error": "Room not found."
        }), 404

    result = []

    for username in rooms[room_id]["members"]:
        key = room_id + "_" + username

        timer = timers.get(key, {
            "total": 0,
            "started_at": None
        })

        total = timer["total"]

        if timer["started_at"] is not None:
            total += time.time() - timer["started_at"]

        result.append({
            "username": username,
            "seconds": int(total),
            "running": timer["started_at"] is not None
        })

    return jsonify(result)


# =====================================
# Study Rooms: Send Message
# =====================================

@app.route("/api/rooms/<room_id>/messages", methods=["POST"])
def send_message(room_id):
    data = request.get_json() or {}

    username = data.get("username", "").strip()
    message_text = data.get("message", "").strip()

    if room_id not in rooms:
        return jsonify({
            "error": "Room not found."
        }), 404

    if username not in rooms[room_id]["members"]:
        return jsonify({
            "error": "You are not a room member."
        }), 403

    if not message_text:
        return jsonify({
            "error": "Message is required."
        }), 400

    if room_id not in messages:
        messages[room_id] = []

    new_message = {
        "username": username,
        "message": message_text
    }

    messages[room_id].append(new_message)

    save_data()

    return jsonify({
        "message": "Message sent!",
        "data": new_message
    })


# =====================================
# Study Rooms: Get Messages
# =====================================

@app.route("/api/rooms/<room_id>/messages", methods=["GET"])
def get_messages(room_id):
    if room_id not in rooms:
        return jsonify({
            "error": "Room not found."
        }), 404

    return jsonify(messages.get(room_id, []))


# =====================================
# Study Planner: Data
# =====================================

planner_file = "planner_data.json"


def load_planner():
    if os.path.exists(planner_file):
        with open(planner_file, "r", encoding="utf-8") as file:
            return json.load(file)
    return []


def save_planner():
    with open(planner_file, "w", encoding="utf-8") as file:
        json.dump(
            planner_subjects,
            file,
            ensure_ascii=False,
            indent=4
        )


planner_subjects = load_planner()


# =====================================
# Study Planner: Priority Calculation
# =====================================

def calculate_priority(subject):
    try:
        parts = subject["date"].replace("-", "/").split("/")

        if len(parts) != 3:
            raise ValueError

        a, b, c = map(int, parts)

        if a >= 1000:
            year, month, day = a, b, c
        else:
            day, month, year = a, b, c

        if year < 1700:
            exam_date = jdatetime.date(
                year, month, day
            ).togregorian()
        else:
            exam_date = date(year, month, day)

        days_left = (exam_date - date.today()).days
        days_left = max(0, days_left)

        mastery_score = {
            "1": 30,
            "2": 20,
            "3": 10
        }.get(str(subject["mastery"]), 10)

        urgency_score = max(0, 30 - days_left)

        subject["days_left"] = days_left
        subject["priority"] = urgency_score + mastery_score

    except (ValueError, TypeError, KeyError):
        subject["days_left"] = None
        subject["priority"] = 0

    return subject


# =====================================
# Study Planner: Get Subjects
# =====================================

@app.route("/api/planner", methods=["GET"])
def get_planner():
    sorted_subjects = [
        calculate_priority(subject.copy())
        for subject in planner_subjects
    ]

    sorted_subjects.sort(
        key=lambda subject: subject["priority"],
        reverse=True
    )

    return jsonify(sorted_subjects)


# =====================================
# Study Planner: Add Subject
# =====================================

@app.route("/api/planner", methods=["POST"])
def add_planner_subject():
    data = request.get_json() or {}

    name = data.get("name", "").strip()
    exam_date = data.get("date", "").strip()
    mastery = data.get("mastery")

    if not name or not exam_date:
        return jsonify({
            "error": "نام درس و تاریخ امتحان الزامی است."
        }), 400

    if str(mastery) not in ["1", "2", "3"]:
        return jsonify({
            "error": "میزان تسلط نامعتبر است."
        }), 400

    subject = {
        "id": str(uuid.uuid4()),
        "name": name,
        "date": exam_date,
        "mastery": str(mastery)
    }

    planner_subjects.append(subject)
    save_planner()

    return jsonify(subject), 201


# =====================================
# Study Planner: Edit Subject
# =====================================

@app.route("/api/planner/<subject_id>", methods=["PUT"])
def edit_planner_subject(subject_id):
    data = request.get_json() or {}

    for subject in planner_subjects:
        if subject["id"] == subject_id:
            name = data.get("name", subject["name"]).strip()
            exam_date = data.get("date", subject["date"]).strip()
            mastery = str(
                data.get("mastery", subject["mastery"])
            )

            if not name or not exam_date or mastery not in ["1", "2", "3"]:
                return jsonify({
                    "error": "اطلاعات واردشده معتبر نیست."
                }), 400

            subject["name"] = name
            subject["date"] = exam_date
            subject["mastery"] = mastery

            save_planner()
            return jsonify(subject)

    return jsonify({
        "error": "درس پیدا نشد."
    }), 404


# =====================================
# Study Planner: Delete Subject
# =====================================

@app.route("/api/planner/<subject_id>", methods=["DELETE"])
def delete_planner_subject(subject_id):
    global planner_subjects

    for subject in planner_subjects:
        if subject["id"] == subject_id:
            planner_subjects.remove(subject)
            save_planner()

            return jsonify({
                "message": "درس حذف شد."
            })

    return jsonify({
        "error": "درس پیدا نشد."
    }), 404


# =====================================
# Smart Daily Study Plan
# =====================================

@app.route("/api/planner/today", methods=["GET"])
def generate_daily_plan():
    subjects = [
        calculate_priority(subject.copy())
        for subject in planner_subjects
    ]

    subjects = [
        subject for subject in subjects
        if subject["days_left"] is not None
    ]

    subjects.sort(
        key=lambda subject: subject["priority"],
        reverse=True
    )

    total_minutes = 180
    plan = []

    if not subjects:
        return jsonify({
            "message": "هنوز درسی برای برنامه‌ریزی وجود ندارد.",
            "plan": []
        })

    total_priority = sum(
        subject["priority"] for subject in subjects
    )

    allocated_minutes = 0

    for index, subject in enumerate(subjects):
        if index == len(subjects) - 1:
            minutes = total_minutes - allocated_minutes
        elif total_priority > 0:
            minutes = round(
                total_minutes *
                subject["priority"] /
                total_priority
            )
        else:
            minutes = round(
                total_minutes / len(subjects)
            )

        allocated_minutes += minutes

        plan.append({
            "name": subject["name"],
            "minutes": minutes,
            "priority": subject["priority"],
            "days_left": subject["days_left"]
        })

    return jsonify({
        "total_minutes": total_minutes,
        "plan": plan
    })


# =====================================
# Study Timer API: Save Study Session
# =====================================

@app.route("/api/study/session", methods=["POST"])
def save_study_session():
    data = request.get_json() or {}

    subject = data.get("subject", "").strip()
    minutes = data.get("minutes", 0)

    if not subject:
        return jsonify({
            "error": "نام درس الزامی است."
        }), 400

    try:
        minutes = int(minutes)
    except (ValueError, TypeError):
        return jsonify({
            "error": "زمان مطالعه نامعتبر است."
        }), 400

    if minutes <= 0:
        return jsonify({
            "error": "زمان مطالعه باید بیشتر از صفر باشد."
        }), 400

    save_progress(subject, minutes)

    return jsonify({
        "message": "زمان مطالعه با موفقیت ثبت شد! 💜",
        "subject": subject,
        "minutes": minutes
    })


# =====================================
# Progress Statistics API
# =====================================

@app.route("/api/progress/stats", methods=["GET"])
def get_progress_stats():

    if os.path.exists("progress.json"):
        with open("progress.json", "r", encoding="utf-8") as file:
            records = json.load(file)
    else:
        records = []

    today = date.today()
    today_text = today.strftime("%Y-%m-%d")

    total_minutes = 0
    today_minutes = 0
    subjects = {}
    weekly = {}

    for i in range(7):
        day = today - timedelta(days=6-i)
        weekly[day.strftime("%Y-%m-%d")] = 0

    for record in records:
        try:
            minutes = int(record.get("minutes", 0))
        except (ValueError, TypeError):
            continue

        if minutes <= 0:
            continue

        total_minutes += minutes

        subject = record.get("subject", "نامشخص")
        subjects[subject] = subjects.get(subject, 0) + minutes

        record_date = record.get("date")

        if record_date == today_text:
            today_minutes += minutes

        if record_date in weekly:
            weekly[record_date] += minutes

    return jsonify({
        "total_minutes": total_minutes,
        "today_minutes": today_minutes,
        "subjects": subjects,
        "weekly": weekly
    })


@app.route("/api/game/stats", methods=["GET"])
def get_game_stats():
    data = game.load_game()

    xp = data.get("xp", 0)
    level = data.get("level", 1)

    current_level_xp = xp % 100
    next_level_xp = 100
    progress_percent = current_level_xp

    return jsonify({
        "xp": xp,
        "coins": data.get("coins", 0),
        "level": level,
        "unlocked_levels": data.get("unlocked_levels", 1),
        "current_level_xp": current_level_xp,
        "next_level_xp": next_level_xp,
        "progress_percent": progress_percent
    })


@app.route("/api/goals/stats", methods=["GET"])
def get_goals_stats():

    # Load goals
    if os.path.exists("goals.json"):
        with open("goals.json", "r", encoding="utf-8") as file:
            goals = json.load(file)
    else:
        goals = {}

    # Load study records
    if os.path.exists("progress.json"):
        with open("progress.json", "r", encoding="utf-8") as file:
            records = json.load(file)
    else:
        records = []

    # Normalize subject names
    def normalize(name):
        name = name.strip().lower().replace(" ", "")

        aliases = {
            "math": "ریاضی",
            "ریاضی": "ریاضی",
            "رساضی": "ریاضی",
            "science": "علوم",
            "sience": "علوم",
            "علوم": "علوم",
            "persian": "فارسی",
            "فارسی": "فارسی"
        }

        return aliases.get(name, name)

    studied = {}

    for record in records:
        subject = normalize(record.get("subject", ""))
        minutes = record.get("minutes", 0)

        studied[subject] = studied.get(subject, 0) + minutes

    completed = 0
    details = []

    for subject, target in goals.items():
        name = normalize(subject)
        current = studied.get(name, 0)

        if current >= target:
            completed += 1

        details.append({
            "subject": subject,
            "target": target,
            "studied": current,
            "completed": current >= target
        })

    return jsonify({
        "completed": completed,
        "total": len(goals),
        "details": details
    })

# =====================================
# Recent Study Activities API
# =====================================

@app.route("/api/progress/recent", methods=["GET"])
def get_recent_activities():

    if os.path.exists("progress.json"):
        with open("progress.json", "r", encoding="utf-8") as file:
            records = json.load(file)
    else:
        records = []

    recent = []

    for record in reversed(records):
        recent.append({
            "subject": record.get("subject", "نامشخص"),
            "minutes": record.get("minutes", 0),
          "date": record.get("date") or "ثبت قدیمی"
        })

        if len(recent) == 5:
            break

    return jsonify({
        "activities": recent
    })

# =====================================
# Run Server
# =====================================
# Authentication Pages

@app.route("/register")
def register_page():
    return render_template("register.html")


@app.route("/login")
def login_page():
    return render_template("login.html")

@app.route("/profile")
def profile_page():
    if "user_id" not in session:
        return redirect("/login")

    with sqlite3.connect(DATABASE_FILE) as conn:
        conn.row_factory = sqlite3.Row

        user = conn.execute(
            "SELECT * FROM users WHERE id = ?",
            (session["user_id"],)
        ).fetchone()

    if user is None:
        session.clear()
        return redirect("/login")

    profile = dict(user)
    profile["favorite_subjects"] = json.loads(
        profile["favorite_subjects"]
    )

    return render_template(
        "profile.html",
        profile=profile
    )

# Save Personal Profile API

@app.route("/api/profile", methods=["POST"])
def save_profile_api():

    if "user_id" not in session:
        return jsonify({"error": "Please login first."}), 401

    try:
        data = json.loads(request.form.get("profile", "{}"))

        full_name = str(data.get("full_name", "")).strip()
        grade = str(data.get("grade", "")).strip()
        school = str(data.get("school", "")).strip()
        bio = str(data.get("bio", "")).strip()
        language = data.get("language", "fa")
        theme = data.get("theme", "dark")
        daily_goal = int(data.get("daily_goal", 60))

        if len(full_name) > 100 or len(grade) > 50:
            return jsonify({"error": "Invalid profile information."}), 400

        if len(school) > 120 or len(bio) > 500:
            return jsonify({"error": "Some fields are too long."}), 400

        if language not in ["fa", "en", "ar", "fr", "de", "es"]:
            return jsonify({"error": "Invalid language."}), 400

        if theme not in ["dark", "light"]:
            return jsonify({"error": "Invalid theme."}), 400

        if not 5 <= daily_goal <= 1440:
            return jsonify({"error": "Daily goal must be between 5 and 1440."}), 400

        subjects_text = str(data.get("favorite_subjects", ""))
        subjects = [
            item.strip()
            for item in subjects_text.split(",")
            if item.strip()
        ]

        if len(subjects) > 20 or any(len(item) > 50 for item in subjects):
            return jsonify({"error": "Invalid favorite subjects."}), 400

        avatar_url = None
        avatar_file = request.files.get("avatar")

        if avatar_file and avatar_file.filename:
            image_data = avatar_file.stream.read(2 * 1024 * 1024 + 1)

            if len(image_data) > 2 * 1024 * 1024:
                return jsonify({"error": "Image must be under 2 MB."}), 400

            if image_data.startswith(b"\x89PNG\r\n\x1a\n"):
                extension = "png"
            elif image_data.startswith(b"\xff\xd8\xff"):
                extension = "jpg"
            elif (
                len(image_data) >= 12
                and image_data[:4] == b"RIFF"
                and image_data[8:12] == b"WEBP"
            ):
                extension = "webp"
            else:
                return jsonify({"error": "Only valid PNG, JPG or WEBP images are allowed."}), 400

            avatar_folder = os.path.join(
                "static", "uploads", "avatars"
            )
            os.makedirs(avatar_folder, exist_ok=True)

            filename = f"user_{session['user_id']}_{uuid.uuid4().hex}.{extension}"
            avatar_path = os.path.join(avatar_folder, filename)

            with open(avatar_path, "wb") as image:
                image.write(image_data)

            with sqlite3.connect(DATABASE_FILE) as conn:
                conn.execute(
                    "UPDATE users SET avatar_filename = ? WHERE id = ?",
                    (filename, session["user_id"])
                )

            avatar_url = url_for(
                "static",
                filename=f"uploads/avatars/{filename}"
            )

        with sqlite3.connect(DATABASE_FILE) as conn:
            conn.execute("""
                UPDATE users SET
                    full_name = ?,
                    grade = ?,
                    school = ?,
                    bio = ?,
                    language = ?,
                    theme = ?,
                    daily_goal = ?,
                    favorite_subjects = ?
                WHERE id = ?
            """, (
                full_name,
                grade,
                school,
                bio,
                language,
                theme,
                daily_goal,
                json.dumps(subjects, ensure_ascii=False),
                session["user_id"]
            ))

        result = {
            "message": "Profile saved successfully!"
        }

        if avatar_url:
            result["avatar_url"] = avatar_url

        return jsonify(result), 200

    except (ValueError, TypeError, json.JSONDecodeError):
        return jsonify({"error": "Invalid profile data."}), 400

@app.route("/ai")
def ai_page():
    return render_template("ai.html")


@app.route("/api/ai/chat", methods=["POST"])
@login_required
def ai_chat():
    data = request.get_json() or {}
    user_message = data.get("message", "").strip()

    if not user_message:
        return jsonify({"error": "پیام خالی است."}), 400

    user_id = session["user_id"]

    try:
        chat_history = [
            {
                "role": "system",
                "content": (
                    "تو دستیار آموزشی StudyMind هستی. "
                    "با زبان فارسی، دوستانه و دقیق به دانش‌آموزان کمک کن."
                )
            }
        ]

        chat_history.extend(get_user_ai_history(user_id))

        chat_history.append({
            "role": "user",
            "content": user_message
        })

        response = requests.post(
            "http://localhost:11434/api/chat",
            json={
                "model": "qwen2.5:3b",
                "messages": chat_history,
                "stream": False
            },
            timeout=120
        )

        response.raise_for_status()
        result = response.json()
        ai_reply = result["message"]["content"]

        save_user_ai_message(user_id, "user", user_message)
        save_user_ai_message(user_id, "assistant", ai_reply)

        return jsonify({"reply": ai_reply})

    except requests.RequestException as error:
        return jsonify({
            "error": "ارتباط با هوش مصنوعی برقرار نشد: " + str(error)
        }), 503

init_db()

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=False
    )
