"""REST API tests: status codes, response bodies, permissions and bad input."""
import pytest

from conftest import VALID_BUG


# ---------- Login and permissions ----------

def test_login_with_correct_password(anonymous):
    response = anonymous.post("/api/login", json={"username": "tester", "password": "test123"})
    assert response.status_code == 200
    assert response.get_json() == {"username": "tester", "role": "tester"}


@pytest.mark.parametrize("body", [
    {"username": "tester", "password": "wrong"},
    {"username": "nobody", "password": "test123"},
    {"username": "tester", "password": "' OR '1'='1"},
    {"username": "tester' --", "password": "x"},
    {"username": 1, "password": None},
    {}, ["not", "an", "object"],
])
def test_login_is_refused(anonymous, body):
    assert anonymous.post("/api/login", json=body).status_code == 401


@pytest.mark.parametrize("method,url", [
    ("get", "/api/bugs"), ("post", "/api/bugs"), ("get", "/api/bugs/1"),
    ("patch", "/api/bugs/1/status"), ("get", "/api/stats"),
])
def test_api_needs_login(anonymous, method, url):
    assert getattr(anonymous, method)(url).status_code == 401


def test_logout_ends_the_session(tester):
    tester.post("/logout")
    assert tester.get("/api/bugs").status_code == 401


# ---------- Creating and reading bugs ----------

def test_create_then_read_bug(tester):
    created = tester.post("/api/bugs", json=VALID_BUG)
    assert created.status_code == 201
    body = created.get_json()
    assert body["status"] == "New"
    assert body["reporter"] == "tester"
    assert tester.get(f"/api/bugs/{body['id']}").get_json() == body


def test_invalid_bug_is_not_saved(tester):
    response = tester.post("/api/bugs", json={**VALID_BUG, "title": "  "})
    assert response.status_code == 400
    assert "title" in response.get_json()["errors"]
    assert tester.get("/api/bugs").get_json() == []


def test_broken_json_gives_400_not_500(tester):
    response = tester.post("/api/bugs", data="{broken", content_type="application/json")
    assert response.status_code == 400


def test_missing_bug_gives_404(tester):
    assert tester.get("/api/bugs/999").status_code == 404
    assert tester.get("/api/bugs/" + "9" * 30).status_code == 404  # too big for SQLite
    assert tester.patch("/api/bugs/999/status", json={"status": "Fixed"}).status_code == 404


def test_kannada_text_is_saved_correctly(tester):
    title = "ಲಾಗಿನ್ ಕೆಲಸ ಮಾಡುತ್ತಿಲ್ಲ"
    assert tester.post("/api/bugs", json={**VALID_BUG, "title": title}).get_json()["title"] == title


def test_script_in_title_is_escaped(tester):
    tester.post("/api/bugs", json={**VALID_BUG, "title": "<script>alert(1)</script>"})
    page = tester.get("/").get_data(as_text=True)
    assert "<script>alert(1)" not in page
    assert "&lt;script&gt;" in page


# ---------- Filters ----------

def test_filter_by_severity(tester):
    for severity in ("Low", "High", "High"):
        tester.post("/api/bugs", json={**VALID_BUG, "severity": severity})
    result = tester.get("/api/bugs?severity=High").get_json()
    assert [b["severity"] for b in result] == ["High", "High"]


def test_filter_by_severity_and_status(tester, dev, bug):
    tester.post("/api/bugs", json=VALID_BUG)
    dev.patch(f"/api/bugs/{bug['id']}/status", json={"status": "In Progress"})
    result = tester.get("/api/bugs?severity=High&status=In Progress").get_json()
    assert [b["id"] for b in result] == [bug["id"]]


@pytest.mark.parametrize("query", ["severity=Urgent", "status=Done", "severity="])
def test_unknown_filter_gives_400(tester, query):
    assert tester.get(f"/api/bugs?{query}").status_code == 400


# ---------- Status changes ----------

def test_full_life_cycle(tester, dev, bug):
    url = f"/api/bugs/{bug['id']}/status"
    steps = [(dev, "In Progress"), (dev, "Fixed"), (tester, "Reopened"),
             (dev, "In Progress"), (dev, "Fixed"), (tester, "Verified"), (tester, "Closed")]
    for client, status in steps:
        response = client.patch(url, json={"status": status})
        assert response.status_code == 200
        assert response.get_json()["status"] == status


def test_cannot_skip_steps(tester, bug):
    response = tester.patch(f"/api/bugs/{bug['id']}/status", json={"status": "Closed"})
    assert response.status_code == 409
    assert tester.get(f"/api/bugs/{bug['id']}").get_json()["status"] == "New"


def test_tester_cannot_do_developer_move(tester, bug):
    response = tester.patch(f"/api/bugs/{bug['id']}/status", json={"status": "In Progress"})
    assert response.status_code == 409


@pytest.mark.parametrize("status", ["Done", "", None, 5, ["Fixed"]])
def test_unknown_status_gives_400(tester, bug, status):
    response = tester.patch(f"/api/bugs/{bug['id']}/status", json={"status": status})
    assert response.status_code == 400


def test_stats_count_each_status(tester, dev, bug):
    tester.post("/api/bugs", json=VALID_BUG)
    dev.patch(f"/api/bugs/{bug['id']}/status", json={"status": "In Progress"})
    assert tester.get("/api/stats").get_json() == {"New": 1, "In Progress": 1}
