"""Page Object Model: each class knows one page, so tests read like user steps.

If an element's id changes, only this file needs fixing.
"""
from selenium.common.exceptions import WebDriverException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait


class Page:
    def __init__(self, driver, url):
        self.driver, self.url = driver, url

    def find(self, element_id):
        """Wait up to 5 seconds for the element, instead of using sleep()."""
        return WebDriverWait(self.driver, 5).until(
            EC.visibility_of_element_located((By.ID, element_id)))

    def text(self, element_id):
        return self.find(element_id).text

    def submit(self, button):
        """Click a button, then wait until the old page has gone."""
        old_page = self.driver.find_element(By.TAG_NAME, "html")
        button.click()
        # Chrome can raise a short-lived error mid-navigation, so keep polling.
        WebDriverWait(self.driver, 5, ignored_exceptions=[WebDriverException]).until(
            EC.staleness_of(old_page))


class LoginPage(Page):
    def log_in(self, username, password):
        self.driver.get(self.url + "/login")
        self.find("username").send_keys(username)
        self.find("password").send_keys(password)
        self.submit(self.find("login"))


class BugListPage(Page):
    def open(self):
        self.driver.get(self.url + "/")

    def filter_by(self, severity):
        Select(self.find("severity")).select_by_visible_text(severity)
        self.submit(self.find("filter"))

    def severities(self):
        return [e.text for e in self.driver.find_elements(By.CSS_SELECTOR, ".bug .severity")]


class NewBugPage(Page):
    def report(self, title, steps, severity):
        self.driver.get(self.url + "/bugs/new")
        self.find("title").send_keys(title)
        self.find("steps").send_keys(steps)
        Select(self.find("severity")).select_by_visible_text(severity)
        self.submit(self.find("save"))


class BugPage(Page):
    def open(self, bug_id):
        self.driver.get(f"{self.url}/bugs/{bug_id}")

    def choices(self):
        return [e.text for e in self.driver.find_elements(By.NAME, "status")]

    def move_to(self, status):
        self.submit(self.driver.find_element(By.CSS_SELECTOR, f'button[value="{status}"]'))
