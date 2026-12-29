"""Tests for detector.py. All personal data here is made up."""

import pytest

from detector import detect, find_emails, find_phones


# ---------- Emails ----------

@pytest.mark.parametrize("email", [
    "riya@example.com",
    "riya.k@mail.example.co.in",
    "riya+news@example.com",
])
def test_finds_valid_email(email):
    findings = find_emails("Write to " + email + " today")
    assert len(findings) == 1
    assert findings[0]["text"] == email


def test_email_does_not_include_final_full_stop():
    findings = find_emails("My email is riya@example.com.")
    assert len(findings) == 1
    assert findings[0]["text"] == "riya@example.com"


@pytest.mark.parametrize("text", [
    "riya.k@okaxis",
    "Pay riya.k@okaxis.",
    "riya@",
    "@example.com",
    "",
])
def test_ignores_invalid_email(text):
    assert find_emails(text) == []


# ---------- Phones ----------

@pytest.mark.parametrize("phone", [
    "9876543210",
    "6876543210",
    "98765 43210",
    "98765-43210",
    "+919876543210",
    "+91 98765-43210",
    "91-9876543210",
    "09876543210",
    "9123456789",  # here 91 is part of the number, not a prefix
])
def test_finds_valid_phone(phone):
    findings = find_phones("Call " + phone + " today")
    assert len(findings) == 1
    assert findings[0]["text"] == phone


@pytest.mark.parametrize("text", [
    "5876543210",           # starts with 5
    "987654321",            # only 9 digits
    "98765432101",          # 11 digits
    "1239876543210",        # valid number hidden inside a longer one
    "+91 98765432101",      # too many digits after the prefix
    "9876543210987654",     # 16 digits
    "9876 5432 1098 7654",  # 16 digits in groups of 4
    "987-654-3210",         # separators in places we do not support
    "",
])
def test_ignores_invalid_phone(text):
    assert find_phones(text) == []


# ---------- Both together ----------

def test_detect_returns_all_details():
    assert detect("Call 9876543210") == [
        {"type": "phone", "text": "9876543210", "start": 5, "end": 15},
    ]


def test_detect_sorts_by_position():
    text = "Call 9876543210 or email riya@example.com or call 8765432109"
    findings = detect(text)

    types = [finding["type"] for finding in findings]
    assert types == ["phone", "email", "phone"]

    for finding in findings:
        assert text[finding["start"]:finding["end"]] == finding["text"]


def test_detect_reports_both_when_they_overlap():
    findings = detect("9876543210@example.com")
    types = [finding["type"] for finding in findings]
    assert types == ["email", "phone"]


def test_detect_returns_empty_list_when_nothing_found():
    assert detect("") == []
    assert detect("Hello there") == []
