import sqlite3
from contextlib import closing
from datetime import date, timedelta
from pathlib import Path

DB_PATH = Path(__file__).parent / "varis.db"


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