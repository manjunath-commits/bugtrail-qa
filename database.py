"""All SQL lives here. Every query uses ? placeholders to prevent SQL injection."""
import sqlite3
from pathlib import Path

from werkzeug.security import generate_password_hash

SCHEMA = Path(__file__).with_name("schema.sql")
DEMO_USERS = [("tester", "test123", "tester"), ("dev", "dev123", "developer")]


def connect(path):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def init(path):
    """Create the tables and the two demo users if they do not exist."""
    db = connect(path)
    db.executescript(SCHEMA.read_text(encoding="utf-8"))
    for username, password, role in DEMO_USERS:
        db.execute(
            "INSERT OR IGNORE INTO users (username, password_hash, role) VALUES (?, ?, ?)",
            (username, generate_password_hash(password, method="pbkdf2:sha256"), role),
        )
    db.commit()
    db.close()


def find_user(db, username):
    return db.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()


def create_bug(db, data, user_id):
    with db:  # one transaction: both inserts succeed, or neither does
        cursor = db.execute(
            "INSERT INTO bugs (title, steps, severity, reported_by) VALUES (?, ?, ?, ?)",
            (data["title"].strip(), data["steps"].strip(), data["severity"], user_id),
        )
        db.execute(
            "INSERT INTO history (bug_id, old_status, new_status, changed_by) VALUES (?, NULL, 'New', ?)",
            (cursor.lastrowid, user_id),
        )
    return cursor.lastrowid


def get_bug(db, bug_id):
    return db.execute(
        "SELECT b.*, u.username AS reporter FROM bugs b "
        "JOIN users u ON u.id = b.reported_by WHERE b.id = ?", (bug_id,)
    ).fetchone()


def list_bugs(db, severity=None, status=None):
    return db.execute(
        "SELECT b.*, u.username AS reporter FROM bugs b "
        "JOIN users u ON u.id = b.reported_by "
        "WHERE (? IS NULL OR b.severity = ?) AND (? IS NULL OR b.status = ?) "
        "ORDER BY b.id DESC", (severity, severity, status, status)
    ).fetchall()


def change_status(db, bug_id, old, new, user_id):
    with db:
        db.execute("UPDATE bugs SET status = ? WHERE id = ?", (new, bug_id))
        db.execute(
            "INSERT INTO history (bug_id, old_status, new_status, changed_by) VALUES (?, ?, ?, ?)",
            (bug_id, old, new, user_id),
        )


def get_history(db, bug_id):
    return db.execute(
        "SELECT h.*, u.username FROM history h JOIN users u ON u.id = h.changed_by "
        "WHERE h.bug_id = ? ORDER BY h.id", (bug_id,)
    ).fetchall()


def count_by_status(db):
    rows = db.execute("SELECT status, COUNT(*) AS total FROM bugs GROUP BY status")
    return {row["status"]: row["total"] for row in rows}
