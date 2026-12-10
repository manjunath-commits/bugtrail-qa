"""Database tests: use SQL to check what was really stored, not just what the app says."""
import sqlite3
from pathlib import Path

import pytest

import database
from conftest import VALID_BUG


def test_bug_is_stored_once_with_correct_values(db, bug):
    rows = db.execute("SELECT title, severity, status FROM bugs").fetchall()
    assert [tuple(r) for r in rows] == [(VALID_BUG["title"], "High", "New")]


def test_status_change_writes_history(db, dev, bug):
    dev.patch(f"/api/bugs/{bug['id']}/status", json={"status": "In Progress"})
    rows = db.execute(
        "SELECT h.old_status, h.new_status, u.username FROM history h "
        "JOIN users u ON u.id = h.changed_by ORDER BY h.id").fetchall()
    assert [tuple(r) for r in rows] == [(None, "New", "tester"), ("New", "In Progress", "dev")]


def test_refused_change_writes_no_history(db, tester, bug):
    tester.patch(f"/api/bugs/{bug['id']}/status", json={"status": "Closed"})
    assert db.execute("SELECT COUNT(*) FROM history").fetchone()[0] == 1


def test_latest_history_matches_bug_status(db, dev, bug):
    """Data integrity: find bugs whose status differs from their newest history row."""
    dev.patch(f"/api/bugs/{bug['id']}/status", json={"status": "In Progress"})
    mismatches = db.execute(
        "SELECT b.id FROM bugs b JOIN history h ON h.bug_id = b.id "
        "WHERE h.id = (SELECT MAX(id) FROM history WHERE bug_id = b.id) "
        "AND h.new_status <> b.status").fetchall()
    assert mismatches == []


def test_failed_save_is_rolled_back(db, bug):
    """If the history insert fails, the status update must be undone too."""
    with pytest.raises(sqlite3.IntegrityError):
        database.change_status(db, bug["id"], "New", "In Progress", user_id=999)
    assert database.get_bug(db, bug["id"])["status"] == "New"


def test_passwords_are_not_stored_as_plain_text(db):
    for row in db.execute("SELECT password_hash FROM users"):
        assert row["password_hash"] not in ("test123", "dev123")


@pytest.mark.parametrize("sql", [
    "INSERT INTO bugs (title, steps, severity, reported_by) VALUES ('', 's', 'Low', 1)",
    "INSERT INTO bugs (title, steps, severity, reported_by) VALUES ('t', 's', 'Urgent', 1)",
    "INSERT INTO bugs (title, steps, severity, reported_by) VALUES ('t', 's', 'Low', 999)",
    "INSERT INTO bugs (title, steps, severity, status, reported_by) VALUES ('t', 's', 'Low', 'Done', 1)",
    "INSERT INTO users (username, password_hash, role) VALUES ('tester', 'x', 'tester')",
])
def test_database_rejects_bad_rows(db, sql):
    with pytest.raises(sqlite3.IntegrityError):
        db.execute(sql)


def test_practice_queries_all_run(db, bug):
    sql = (Path(__file__).parent.parent / "docs" / "sql_queries.sql").read_text(encoding="utf-8")
    lines = [line for line in sql.splitlines() if not line.startswith("--")]
    queries = [q for q in "\n".join(lines).split(";") if q.strip()]
    assert len(queries) == 6
    for query in queries:
        db.execute(query).fetchall()
