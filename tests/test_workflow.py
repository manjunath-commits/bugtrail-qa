"""Unit tests for the defect life cycle and input rules."""
import pytest

from workflow import STATUSES, TRANSITIONS, can_move, validate_bug

GOOD = {"title": "A bug", "steps": "Do this", "severity": "Low"}


@pytest.mark.parametrize("current,new,role", [
    ("New", "In Progress", "developer"),
    ("In Progress", "Fixed", "developer"),
    ("Fixed", "Verified", "tester"),
    ("Fixed", "Reopened", "tester"),
    ("Verified", "Closed", "tester"),
    ("Closed", "Reopened", "tester"),
    ("Reopened", "In Progress", "developer"),
])
def test_allowed_moves(current, new, role):
    assert can_move(current, new, role)


def test_every_other_move_is_blocked():
    """Decision table: check all 72 status/status/role combinations."""
    allowed = 0
    for current in STATUSES:
        for new in STATUSES:
            for role in ("tester", "developer"):
                expected = TRANSITIONS.get((current, new)) == role
                assert can_move(current, new, role) is expected
                allowed += can_move(current, new, role)
    assert allowed == 7


def test_developer_cannot_verify_own_fix():
    assert not can_move("Fixed", "Verified", "developer")


# Boundary value analysis on title length: the limit is 1 to 100 characters.
@pytest.mark.parametrize("length,valid", [(0, False), (1, True), (99, True), (100, True), (101, False)])
def test_title_length_boundaries(length, valid):
    errors = validate_bug({**GOOD, "title": "x" * length})
    assert ("title" not in errors) is valid


# Equivalence partitioning: one value from each invalid group.
@pytest.mark.parametrize("field,value", [
    ("title", "   "), ("title", None), ("title", 123),
    ("steps", ""), ("steps", None),
    ("severity", "Urgent"), ("severity", "low"), ("severity", None),
])
def test_invalid_values_are_rejected(field, value):
    assert list(validate_bug({**GOOD, field: value})) == [field]


def test_all_errors_are_reported_together():
    assert set(validate_bug({})) == {"title", "steps", "severity"}
