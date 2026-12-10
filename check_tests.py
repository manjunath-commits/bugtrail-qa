"""Test the tests (mutation testing).

Copies the project, breaks one line on purpose, and runs the tests.
If the tests still pass, they missed the bug. Run: python check_tests.py
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).parent

# (what we break, file, original code, broken code)
BUGS = [
    ("Login accepts any password", "app.py",
     'not check_password_hash(user["password_hash"], password)', "False"),
    ("Pages open without login", "app.py",
     'if "user_id" not in session:', "if False:"),
    ("Blank titles are accepted", "workflow.py",
     "or not title.strip():", "or False:"),
    ("Title limit is off by one", "workflow.py",
     "> MAX_TITLE:", ">= MAX_TITLE:"),
    ("Any role can change status", "workflow.py",
     "return TRANSITIONS.get((current, new)) == role", "return (current, new) in TRANSITIONS"),
    ("Severity filter is ignored", "database.py",
     "(? IS NULL OR b.severity = ?)", "(? IS NULL OR ? IS NOT NULL)"),
    ("History is saved with wrong status", "database.py",
     "(bug_id, old, new, user_id),", "(bug_id, old, old, user_id),"),
    ("Missing bug returns 200", "app.py",
     'return jsonify(error="Bug not found"), 404', 'return jsonify(error="Bug not found"), 200'),
]


def run_tests(folder):
    return subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-m", "not ui"],
                          cwd=folder, capture_output=True, text=True).returncode


def main():
    caught = 0
    with tempfile.TemporaryDirectory() as temp:
        for number, (name, file, old, new) in enumerate(BUGS):
            copy = Path(temp) / str(number)
            shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns(
                ".git", ".venv", "venv", "__pycache__", ".pytest_cache", "*.db"))
            target = copy / file
            code = target.read_text(encoding="utf-8")
            if old not in code:
                sys.exit(f"Could not find this code in {file}: {old}")
            target.write_text(code.replace(old, new), encoding="utf-8")
            # pytest exit code 1 = tests ran and some failed, which is what we want
            found = run_tests(copy) == 1
            caught += found
            print(f"{'CAUGHT' if found else 'MISSED'}  {name}")
    print(f"\nTests caught {caught} of {len(BUGS)} planted bugs")
    return 0 if caught == len(BUGS) else 1


if __name__ == "__main__":
    sys.exit(main())
