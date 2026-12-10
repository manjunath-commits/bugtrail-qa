# BugTrail QA

A small bug tracker with a full test suite: unit, API, database and browser tests, plus manual test cases.

![Bug list](docs/images/list.png)

## What it does

Testers report bugs and developers fix them. Each bug follows a defect life cycle, and the app blocks any move that breaks the rules.

```
New -> In Progress -> Fixed -> Verified -> Closed
            ^           |                    |
            |           v                    |
            +------- Reopened <--------------+
```

A developer cannot verify their own fix. Only a tester can.

## Tests

| Level | Tests | What they check |
| --- | --- | --- |
| Unit | 23 | Life cycle rules, title length limits, invalid input |
| API | 34 | Status codes, login, permissions, filters, bad JSON, SQL injection, XSS |
| Database | 12 | Stored data, history, constraints, rollback |
| Browser | 7 | Selenium with the Page Object Model |
| **Total** | **76** | |

There are also 18 [manual test cases](docs/manual_test_cases.csv), a [test plan](docs/test_plan.md) and [SQL checks](docs/sql_queries.sql).

### Do the tests really catch bugs?

`check_tests.py` breaks the code on purpose in 8 ways and runs the tests each time. The tests catch all 8.

## Run it

You need Python 3.10 or newer, and Google Chrome for the browser tests.

```
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000 and log in with a demo account:

| Username | Password | Role |
| --- | --- | --- |
| tester | test123 | Tester |
| dev | dev123 | Developer |

## Run the tests

```
python -m pytest                 # all tests
python -m pytest -m "not ui"     # without the browser
python check_tests.py            # check that the tests catch bugs
```

GitHub Actions runs everything on each push.

## Built with

Python, Flask, SQLite, pytest, Selenium, GitHub Actions
