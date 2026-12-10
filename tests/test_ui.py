"""Browser tests with Selenium. They need Google Chrome installed."""
import os

import pytest
from selenium import webdriver

from pages import BugListPage, BugPage, LoginPage, NewBugPage

pytestmark = pytest.mark.ui


@pytest.fixture
def driver():
    options = webdriver.ChromeOptions()
    if os.environ.get("SHOW_BROWSER") != "1":
        options.add_argument("--headless=new")
    if os.environ.get("CI"):
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
    if os.environ.get("CHROME_BINARY"):
        options.binary_location = os.environ["CHROME_BINARY"]
    driver = webdriver.Chrome(options=options)
    yield driver
    driver.quit()


def test_user_can_log_in(driver, live_url):
    page = LoginPage(driver, live_url)
    page.log_in("tester", "test123")
    assert page.text("current-user") == "tester (tester)"


def test_wrong_password_shows_message(driver, live_url):
    page = LoginPage(driver, live_url)
    page.log_in("tester", "wrong")
    assert page.text("message") == "Wrong username or password"
    assert driver.current_url.endswith("/login")


def test_visitor_is_sent_to_login(driver, live_url):
    driver.get(live_url + "/")
    assert driver.current_url.endswith("/login")


def test_report_a_bug(driver, live_url):
    LoginPage(driver, live_url).log_in("tester", "test123")
    page = NewBugPage(driver, live_url)
    page.report("Cart total is wrong", "Add two items", "Critical")
    assert page.text("bug-title") == "Cart total is wrong"
    assert page.text("status") == "New"


def test_empty_title_shows_error_and_keeps_steps(driver, live_url):
    LoginPage(driver, live_url).log_in("tester", "test123")
    page = NewBugPage(driver, live_url)
    page.report("", "My typed steps", "Low")
    assert page.text("title-error") == "Title is required"
    assert page.find("steps").get_attribute("value") == "My typed steps"


def test_filter_shows_only_chosen_severity(driver, live_url):
    LoginPage(driver, live_url).log_in("tester", "test123")
    form = NewBugPage(driver, live_url)
    form.report("One", "Steps", "Low")
    form.report("Two", "Steps", "High")
    page = BugListPage(driver, live_url)
    page.open()
    page.filter_by("High")
    assert page.severities() == ["High"]


def test_developer_and_tester_close_a_bug_together(driver, live_url):
    login, bug = LoginPage(driver, live_url), BugPage(driver, live_url)
    login.log_in("tester", "test123")
    NewBugPage(driver, live_url).report("Broken link", "Click it", "Medium")
    assert bug.choices() == []  # a tester cannot start the fix

    login.log_in("dev", "dev123")
    bug.open(1)
    bug.move_to("In Progress")
    bug.move_to("Fixed")
    assert bug.choices() == []  # a developer cannot verify their own fix

    login.log_in("tester", "test123")
    bug.open(1)
    bug.move_to("Verified")
    bug.move_to("Closed")
    assert bug.text("status") == "Closed"
