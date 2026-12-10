"""Shared fixtures. Every test gets its own empty database, so tests never affect each other."""
import threading

import pytest
from werkzeug.serving import make_server

import database
from app import create_app

VALID_BUG = {"title": "Login button does nothing", "steps": "1. Open login\n2. Click Log in",
             "severity": "High"}


@pytest.fixture
def db_path(tmp_path):
    return str(tmp_path / "test.db")


@pytest.fixture
def app(db_path):
    app = create_app(db_path)
    app.config["TESTING"] = True
    return app


@pytest.fixture
def anonymous(app):
    return app.test_client()


def _logged_in(app, username, password):
    client = app.test_client()
    response = client.post("/api/login", json={"username": username, "password": password})
    assert response.status_code == 200
    return client


@pytest.fixture
def tester(app):
    return _logged_in(app, "tester", "test123")


@pytest.fixture
def dev(app):
    return _logged_in(app, "dev", "dev123")


@pytest.fixture
def bug(tester):
    """A saved bug in status New."""
    return tester.post("/api/bugs", json=VALID_BUG).get_json()


@pytest.fixture
def db(app, db_path):
    connection = database.connect(db_path)
    yield connection
    connection.close()


@pytest.fixture
def live_url(app):
    """Run the app on a free port so a real browser can open it."""
    server = make_server("127.0.0.1", 0, app, threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
    thread.join()
