"""Defect life cycle rules. No Flask or database code, so it is easy to unit test."""

SEVERITIES = ("Low", "Medium", "High", "Critical")
STATUSES = ("New", "In Progress", "Fixed", "Verified", "Closed", "Reopened")
MAX_TITLE = 100

# (current status, next status) -> role that is allowed to make the move
TRANSITIONS = {
    ("New", "In Progress"): "developer",
    ("In Progress", "Fixed"): "developer",
    ("Fixed", "Verified"): "tester",
    ("Fixed", "Reopened"): "tester",
    ("Verified", "Closed"): "tester",
    ("Closed", "Reopened"): "tester",
    ("Reopened", "In Progress"): "developer",
}


def can_move(current, new, role):
    """Return True if this role may move a bug from current to new."""
    return TRANSITIONS.get((current, new)) == role


def next_statuses(current, role):
    """List the statuses this role may choose next."""
    return [new for (old, new), allowed in TRANSITIONS.items()
            if old == current and allowed == role]


def validate_bug(data):
    """Return a dictionary of field -> error message. Empty means valid."""
    errors = {}
    title = data.get("title")
    if not isinstance(title, str) or not title.strip():
        errors["title"] = "Title is required"
    elif len(title.strip()) > MAX_TITLE:
        errors["title"] = f"Title must be {MAX_TITLE} characters or fewer"

    steps = data.get("steps")
    if not isinstance(steps, str) or not steps.strip():
        errors["steps"] = "Steps to reproduce are required"

    if data.get("severity") not in SEVERITIES:
        errors["severity"] = "Severity must be one of: " + ", ".join(SEVERITIES)
    return errors
