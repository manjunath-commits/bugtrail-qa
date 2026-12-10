# Test plan: BugTrail

## What is tested
Login, reporting bugs, filtering, status changes, user roles, the REST API and the database.

## What is not tested
Load and performance, mobile browsers, browsers other than Chrome.

## How it is tested

| Level | Tool | File |
| --- | --- | --- |
| Unit | pytest | `tests/test_workflow.py` |
| API | pytest, Flask test client | `tests/test_api.py` |
| Database | pytest, SQL | `tests/test_database.py` |
| Browser | Selenium | `tests/test_ui.py` |
| Manual | By hand | `docs/manual_test_cases.csv` |

## Test design techniques
- **Boundary value analysis:** title length 0, 1, 99, 100 and 101.
- **Equivalence partitioning:** one value from each invalid group.
- **State transition testing:** every step of the defect life cycle.
- **Decision table:** all 72 combinations of current status, new status and role.

## Start when
The app runs and both demo users can log in.

## Stop when
All automated tests pass, every manual case has been run, and no Critical or High bug is open.

## Severity
- **Critical:** data loss, a security hole, or nobody can use the app.
- **High:** a main feature fails with no workaround.
- **Medium:** a feature fails but there is a workaround.
- **Low:** spelling or layout.
