import sqlite3
from contextlib import closing
from datetime import date, timedelta
from pathlib import Path

DB_PATH = Path(__file__).parent / "varis.db"

# A placeholder weekly plan (0 = Monday). Change it any time with the Edit button.
DEFAULT_ROUTINE = [
    (0, "Push day", "Bench press 3x10\nShoulder press 3x10\nTriceps dips 3x12"),
    (1, "Pull day", "Pull-ups 3x8\nRows 3x10\nBiceps curls 3x12"),
    (2, "Legs", "Squats 3x10\nLunges 3x12\nCalf raises 3x15"),
    (3, "Rest", ""),
    (4, "Full body", "Push-ups 3x15\nSquats 3x15\nPlank 3x45s"),
    (5, "Cardio", "Jog or cycle for 30 minutes"),
    (6, "Rest", ""),
]


def today():
    return date.today().isoformat()


def _run(query, params=(), fetch=False):
    """Open the database, run one query, save, close. Returns rows if fetch=True."""
    with closing(sqlite3.connect(DB_PATH)) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.execute(query, params)
        rows = cursor.fetchall() if fetch else None
        conn.commit()
        return rows


def init_db():
    _run(
        """CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            due_date TEXT NOT NULL,
            done INTEGER NOT NULL DEFAULT 0,
            completed_on TEXT
        )"""
    )
    _run(
        """CREATE TABLE IF NOT EXISTS routine (
            weekday INTEGER PRIMARY KEY,
            title TEXT NOT NULL,
            exercises TEXT NOT NULL DEFAULT ''
        )"""
    )
    _run(
        """CREATE TABLE IF NOT EXISTS workout_log (
            day TEXT PRIMARY KEY,
            title TEXT NOT NULL
        )"""
    )
    # fill the weekly plan the very first time only
    if _run("SELECT COUNT(*) AS n FROM routine", fetch=True)[0]["n"] == 0:
        for weekday, title, exercises in DEFAULT_ROUTINE:
            _run(
                "INSERT INTO routine (weekday, title, exercises) VALUES (?, ?, ?)",
                (weekday, title, exercises),
            )


# ---------------- tasks ----------------
def add_task(title, due_date=None):
    _run(
        "INSERT INTO tasks (title, due_date) VALUES (?, ?)",
        (title, due_date or today()),
    )


def get_visible_tasks():
    """Pending tasks due today or overdue, plus tasks completed today."""
    return _run(
        "SELECT * FROM tasks"
        " WHERE (done = 0 AND due_date <= ?) OR (done = 1 AND completed_on = ?)"
        " ORDER BY done, due_date, id",
        (today(), today()),
        fetch=True,
    )


def pending_tasks():
    """Pending tasks due today or overdue (used by the voice briefing)."""
    return _run(
        "SELECT * FROM tasks WHERE done = 0 AND due_date <= ? ORDER BY due_date, id",
        (today(),),
        fetch=True,
    )


def count_later():
    rows = _run(
        "SELECT COUNT(*) AS n FROM tasks WHERE done = 0 AND due_date > ?",
        (today(),),
        fetch=True,
    )
    return rows[0]["n"]


def set_done(task_id, done):
    _run(
        "UPDATE tasks SET done = ?, completed_on = ? WHERE id = ?",
        (1 if done else 0, today() if done else None, task_id),
    )


def postpone_task(task_id):
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    _run("UPDATE tasks SET due_date = ? WHERE id = ?", (tomorrow, task_id))


def delete_task(task_id):
    _run("DELETE FROM tasks WHERE id = ?", (task_id,))


# ---------------- workouts ----------------
def get_routine():
    """All 7 days of the plan, in order (Monday first)."""
    return _run("SELECT * FROM routine ORDER BY weekday", fetch=True)


def get_day_plan(weekday):
    return _run("SELECT * FROM routine WHERE weekday = ?", (weekday,), fetch=True)[0]


def save_day_plan(weekday, title, exercises):
    _run(
        "UPDATE routine SET title = ?, exercises = ? WHERE weekday = ?",
        (title, exercises, weekday),
    )


def set_workout_done(day, title, done):
    if done:
        _run("INSERT OR REPLACE INTO workout_log (day, title) VALUES (?, ?)", (day, title))
    else:
        _run("DELETE FROM workout_log WHERE day = ?", (day,))


def logged_days(start, end):
    """The set of dates between start and end (inclusive) with a finished workout."""
    rows = _run(
        "SELECT day FROM workout_log WHERE day >= ? AND day <= ?",
        (start, end),
        fetch=True,
    )
    return {row["day"] for row in rows}


def is_workout_done(day):
    return day in logged_days(day, day)