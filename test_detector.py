"""Tests for detector.py. All personal data here is made up."""

import pytest

from detector import detect, find_emails, find_pans, find_phones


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


@pytest.mark.parametrize("text, expected", [
    ("o'brien@example.com", "o'brien@example.com"),
    ("'riya@example.com'", "riya@example.com"),
    ("'o'brien@example.com'", "o'brien@example.com"),
])
def test_email_keeps_apostrophe_but_not_outer_quotes(text, expected):
    findings = find_emails(text)
    assert len(findings) == 1
    assert findings[0]["text"] == expected


@pytest.mark.parametrize("text", [
    "riya'@example.com",  # nothing between the apostrophe and @
    "o'brien@okaxis",     # no dot after @
])
def test_ignores_invalid_email_with_apostrophe(text):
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
    "",
])
def test_ignores_invalid_phone(text):
    assert find_phones(text) == []


@pytest.mark.parametrize("phone", [
    "987 654 3210",
    "987-654-3210",
    "987-654 3210",      # one hyphen and one space
    "9876 543 210",
    "9876-543-210",
    "+91 987 654 3210",
    "0987 654 3210",
    "91-9876-543-210",
    "+919876 543 210",
])
def test_finds_phone_with_two_gaps(phone):
    findings = find_phones("Call " + phone + " today")
    assert len(findings) == 1
    assert findings[0]["text"] == phone


@pytest.mark.parametrize("text", [
    "9198 7654 3210",  # 4-4-4 grouping
    "987 654 32101",   # one digit too many at the end
    "1987 654 3210",   # extra digit joined to the start
    "587 654 3210",    # starts with 5
    "987 654 321",     # only 9 digits
    "987654 3210",     # first gap is missing
    "9876 543210",     # second gap is missing
])
def test_ignores_invalid_phone_with_gaps(text):
    assert find_phones(text) == []


@pytest.mark.parametrize("phone", [
    "00919876543210",
    "0091 98765-43210",
    "0091-987-654-3210",
    "0091 9876 543 210",
])
def test_finds_phone_with_0091_prefix(phone):
    findings = find_phones("Call " + phone + " today")
    assert len(findings) == 1
    assert findings[0]["text"] == phone


@pytest.mark.parametrize("text", [
    "100919876543210",   # extra digit before the prefix
    "0091 98765432101",  # too many digits after the prefix
    "0091 5876543210",   # number starts with 5
])
def test_ignores_invalid_phone_with_0091_prefix(text):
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


# ---------- PANs ----------

@pytest.mark.parametrize("pan", [
    "AAAPZ0000A",
    "aaapz0000a",
    "AaaPz0000a",
])
def test_finds_valid_pan(pan):
    findings = find_pans("My PAN is " + pan + " thanks")
    assert len(findings) == 1
    assert findings[0]["text"] == pan


@pytest.mark.parametrize("letter", list("ABCFGHJLPT"))
def test_accepts_every_allowed_fourth_letter(letter):
    pan = "AAA" + letter + "Z0000A"
    findings = find_pans(pan)
    assert len(findings) == 1
    assert findings[0]["text"] == pan


@pytest.mark.parametrize("text", [
    "(AAAPZ0000A).",
    "PAN-AAAPZ0000A",  # a hyphen before the PAN is allowed
])
def test_pan_does_not_include_surrounding_text(text):
    findings = find_pans(text)
    assert len(findings) == 1
    assert findings[0]["text"] == "AAAPZ0000A"


@pytest.mark.parametrize("text", [
    "AAADZ0000A",     # D is not an allowed 4th letter
    "AAAPZ000A",      # only 3 digits
    "AAAPZ00000A",    # 5 digits
    "AAAPZ0000",      # last letter is missing
    "XAAAPZ0000A",    # extra letter before
    "AAAPZ0000AX",    # extra letter after
    "AAAPZ0000A9",    # extra digit after
    "AAAPZ 0000 A",   # spaces inside
    "AAAPZ-0000-A",   # hyphens inside
    "",
])
def test_ignores_invalid_pan(text):
    assert find_pans(text) == []


@pytest.mark.parametrize("text", [
    "PAN_AAAPZ0000A",
    "ID_AAAPZ0000A",
    "AAAPZ0000A_old",
    "मेराAAAPZ0000Aहै",  # Hindi letters on both sides
])
def test_finds_pan_next_to_underscore_or_non_english_letter(text):
    findings = find_pans(text)
    assert len(findings) == 1
    assert findings[0]["text"] == "AAAPZ0000A"


@pytest.mark.parametrize("text", [
    "ID_XAAAPZ0000A",  # English letter joined to the start
    "9AAAPZ0000A",     # digit joined to the start
])
def test_ignores_pan_joined_to_english_letter_or_digit(text):
    assert find_pans(text) == []


def test_detect_includes_pan_in_position_order():
    text = "Call 9876543210, PAN AAAPZ0000A, email riya@example.com"
    findings = detect(text)

    types = [finding["type"] for finding in findings]
    assert types == ["phone", "PAN", "email"]

    for finding in findings:
        assert text[finding["start"]:finding["end"]] == finding["text"]
