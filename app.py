"""BugTrail: a small bug tracker with web pages and a REST API."""
import os
from functools import wraps

from flask import (Flask, abort, flash, g, jsonify, redirect, render_template,
                   request, session, url_for)
from werkzeug.security import check_password_hash

import database
from workflow import SEVERITIES, STATUSES, can_move, next_statuses, validate_bug


def create_app(db_path="bugtrail.db"):
    app = Flask(__name__)
    # Demo default only. Set SECRET_KEY before putting this on the internet.
    app.secret_key = os.environ.get("SECRET_KEY", "demo-only-key")
    app.config["SESSION_COOKIE_SAMESITE"] = "Strict"
    database.init(db_path)

    def db():
        if "db" not in g:
            g.db = database.connect(db_path)
        return g.db

    @app.teardown_appcontext
    def close_db(_error):
        if "db" in g:
            g.pop("db").close()

    def log_in(username, password):
        if not isinstance(username, str) or not isinstance(password, str):
            return False
        user = database.find_user(db(), username)
        if user is None or not check_password_hash(user["password_hash"], password):
            return False
        session.clear()
        session.update(user_id=user["id"], username=user["username"], role=user["role"])
        return True

    def login_required(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            if "user_id" not in session:
                if request.path.startswith("/api/"):
                    return jsonify(error="Login required"), 401
                return redirect(url_for("login"))
            return view(*args, **kwargs)
        return wrapper

    def json_body():
        data = request.get_json(silent=True)
        return data if isinstance(data, dict) else {}

    # ---------- Web pages ----------

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            if log_in(request.form.get("username"), request.form.get("password")):
                return redirect(url_for("index"))
            flash("Wrong username or password")
        return render_template("login.html")

    @app.post("/logout")
    def logout():
        session.clear()
        return redirect(url_for("login"))

    @app.get("/")
    @login_required
    def index():
        severity = request.args.get("severity") or None
        bugs = database.list_bugs(db(), severity=severity)
        return render_template("index.html", bugs=bugs, severities=SEVERITIES, chosen=severity)

    @app.route("/bugs/new", methods=["GET", "POST"])
    @login_required
    def new_bug():
        errors = {}
        if request.method == "POST":
            errors = validate_bug(request.form)
            if not errors:
                bug_id = database.create_bug(db(), request.form, session["user_id"])
                return redirect(url_for("bug_page", bug_id=bug_id))
        return render_template("new.html", errors=errors, form=request.form, severities=SEVERITIES)

    @app.route("/bugs/<int(max=999999999):bug_id>", methods=["GET", "POST"])
    @login_required
    def bug_page(bug_id):
        bug = database.get_bug(db(), bug_id)
        if bug is None:
            abort(404)
        if request.method == "POST":
            new = request.form.get("status")
            if can_move(bug["status"], new, session["role"]):
                database.change_status(db(), bug_id, bug["status"], new, session["user_id"])
            else:
                flash("That status change is not allowed")
            return redirect(url_for("bug_page", bug_id=bug_id))
        return render_template("bug.html", bug=bug, history=database.get_history(db(), bug_id),
                               choices=next_statuses(bug["status"], session["role"]))

    # ---------- REST API ----------

    @app.post("/api/login")
    def api_login():
        data = json_body()
        if log_in(data.get("username"), data.get("password")):
            return jsonify(username=session["username"], role=session["role"])
        return jsonify(error="Wrong username or password"), 401

    @app.get("/api/bugs")
    @login_required
    def api_list():
        severity, status = request.args.get("severity"), request.args.get("status")
        if severity is not None and severity not in SEVERITIES:
            return jsonify(error="Unknown severity"), 400
        if status is not None and status not in STATUSES:
            return jsonify(error="Unknown status"), 400
        return jsonify([dict(bug) for bug in database.list_bugs(db(), severity, status)])

    @app.post("/api/bugs")
    @login_required
    def api_create():
        data = json_body()
        errors = validate_bug(data)
        if errors:
            return jsonify(errors=errors), 400
        bug_id = database.create_bug(db(), data, session["user_id"])
        return jsonify(dict(database.get_bug(db(), bug_id))), 201

    @app.get("/api/bugs/<int(max=999999999):bug_id>")
    @login_required
    def api_get(bug_id):
        bug = database.get_bug(db(), bug_id)
        if bug is None:
            return jsonify(error="Bug not found"), 404
        return jsonify(dict(bug))

    @app.patch("/api/bugs/<int(max=999999999):bug_id>/status")
    @login_required
    def api_status(bug_id):
        bug = database.get_bug(db(), bug_id)
        if bug is None:
            return jsonify(error="Bug not found"), 404
        new = json_body().get("status")
        if new not in STATUSES:
            return jsonify(error="Unknown status"), 400
        if not can_move(bug["status"], new, session["role"]):
            return jsonify(error=f"A {session['role']} cannot move {bug['status']} to {new}"), 409
        database.change_status(db(), bug_id, bug["status"], new, session["user_id"])
        return jsonify(dict(database.get_bug(db(), bug_id)))

    @app.get("/api/stats")
    @login_required
    def api_stats():
        return jsonify(database.count_by_status(db()))

    return app


if __name__ == "__main__":
    create_app().run(port=5000)
