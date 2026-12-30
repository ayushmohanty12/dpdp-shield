"""Tests for detector.py. All personal data here is made up."""

import pytest

from detector import (
    detect,
    find_aadhaar,
    find_emails,
    find_pans,
    find_phones,
    find_upi_ids,
    is_verhoeff_valid,
)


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
        {"type": "PHONE", "text": "9876543210", "start": 5, "end": 15},
    ]


def test_detect_sorts_by_position():
    text = "Call 9876543210 or email riya@example.com or call 8765432109"
    findings = detect(text)

    types = [finding["type"] for finding in findings]
    assert types == ["PHONE", "EMAIL", "PHONE"]

    for finding in findings:
        assert text[finding["start"]:finding["end"]] == finding["text"]


def test_detect_keeps_only_email_when_phone_overlaps():
    findings = detect("9876543210@example.com")
    types = [finding["type"] for finding in findings]
    assert types == ["EMAIL"]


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
    assert types == ["PHONE", "PAN", "EMAIL"]

    for finding in findings:
        assert text[finding["start"]:finding["end"]] == finding["text"]


# ---------- UPI IDs ----------

@pytest.mark.parametrize("text, expected", [
    ("riya.k@okaxis", "riya.k@okaxis"),
    ("9876543210@ybl", "9876543210@ybl"),
    ("riya_k-1@ok2", "riya_k-1@ok2"),
    ("Pay riya.k@okaxis.", "riya.k@okaxis"),
    ("Pay riya.k@okaxis. Thanks", "riya.k@okaxis"),
])
def test_finds_valid_upi_id(text, expected):
    findings = find_upi_ids(text)
    assert len(findings) == 1
    assert findings[0]["type"] == "UPI_ID"
    assert findings[0]["text"] == expected


@pytest.mark.parametrize("text", [
    "riya@example.com",
    "riya.k@mail.example.co.in",
    "riya@my-company.com",
    "riya+news@example.com",
    "o'brien@example.com",
])
def test_upi_ignores_every_part_of_an_email(text):
    assert find_upi_ids(text) == []


@pytest.mark.parametrize("text", [
    "riya@a",      # provider is only 1 character
    "riya@1bank",  # provider starts with a digit
    "@okaxis",     # nothing before @
    "riya@",       # nothing after @
    "",
])
def test_ignores_invalid_upi_id(text):
    assert find_upi_ids(text) == []


# ---------- Overlaps ----------

@pytest.mark.parametrize("text, expected_type", [
    ("9876543210@ybl", "UPI_ID"),         # contains a phone
    ("AAAPZ0000A@okaxis", "UPI_ID"),      # contains a PAN
    ("AAAPZ0000A@example.com", "EMAIL"),  # contains a PAN
])
def test_detect_keeps_only_the_longest_overlap(text, expected_type):
    findings = detect(text)
    assert len(findings) == 1
    assert findings[0]["type"] == expected_type
    assert findings[0]["text"] == text


@pytest.mark.parametrize("text, expected_type", [
    ("2345 6789 0124@example.com", "EMAIL"),  # Aadhaar format runs into an email
    ("98765 43210@example.com", "EMAIL"),     # phone runs into an email
    ("+91 98765 43210@ybl", "PHONE"),         # phone is longer than the UPI ID
    ("aa@bb@example.com", "EMAIL"),           # UPI ID runs into an email
])
def test_detect_stretches_to_cover_every_overlap(text, expected_type):
    findings = detect(text)
    assert len(findings) == 1
    assert findings[0]["type"] == expected_type
    assert findings[0]["text"] == text
    assert findings[0]["start"] == 0
    assert findings[0]["end"] == len(text)


def test_detect_keeps_findings_that_only_touch():
    findings = detect("riya@example.com9876543210")
    assert findings == [
        {"type": "EMAIL", "text": "riya@example.com", "start": 0, "end": 16},
        {"type": "PHONE", "text": "9876543210", "start": 16, "end": 26},
    ]


def test_detect_finds_all_four_types_in_position_order():
    text = "UPI riya.k@okaxis, PAN AAAPZ0000A, call 9876543210, email riya@example.com"
    findings = detect(text)

    types = [finding["type"] for finding in findings]
    assert types == ["UPI_ID", "PAN", "PHONE", "EMAIL"]

    for finding in findings:
        assert text[finding["start"]:finding["end"]] == finding["text"]


# ---------- Aadhaar ----------

@pytest.mark.parametrize("digits, expected", [
    ("234567890124", True),
    ("234567890123", False),  # last digit is wrong
    ("234567890125", False),  # last digit is wrong
    ("234567980124", False),  # 8 and 9 are swapped
])
def test_verhoeff_checksum(digits, expected):
    assert is_verhoeff_valid(digits) == expected


@pytest.mark.parametrize("number, checksum_valid", [
    ("234567890124", True),
    ("2345 6789 0124", True),
    ("2345-6789-0124", True),
    ("234567890123", False),
    ("2345 6789 0123", False),
])
def test_finds_aadhaar(number, checksum_valid):
    findings = find_aadhaar("My ID is " + number + ".")
    assert len(findings) == 1
    assert findings[0]["type"] == "AADHAAR"
    assert findings[0]["text"] == number
    assert findings[0]["checksum_valid"] == checksum_valid


@pytest.mark.parametrize("text", [
    "2345 6789-0124",       # two different gaps
    "2345-67890124",        # second gap is missing
    "23456789 0124",        # first gap is missing
    "134567890124",         # starts with 1
    "034567890124",         # starts with 0
    "23456789012",          # only 11 digits
    "2345678901245",        # 13 digits
    "2345 6789 01245",      # one digit too many at the end
    "4111 1111 1111 1111",  # 16-digit card number
    "4111 2222 3333 4444",  # card number where every group looks possible
    "4111-2222-3333-4444",
    "4111222233334444",
    "",
])
def test_ignores_invalid_aadhaar(text):
    assert find_aadhaar(text) == []


@pytest.mark.parametrize("text, expected_type", [
    ("919876543216", "AADHAAR"),     # same text as a phone, checksum passes
    ("919876543210", "PHONE"),       # same text as a phone, checksum fails
    ("+919876543216", "PHONE"),      # the phone is longer because of the +
    ("234567890124@ybl", "UPI_ID"),  # Aadhaar format inside a UPI ID
])
def test_detect_chooses_between_aadhaar_and_other_types(text, expected_type):
    findings = detect(text)
    assert len(findings) == 1
    assert findings[0]["type"] == expected_type
    assert findings[0]["text"] == text


def test_detect_returns_all_details_for_aadhaar_and_phone():
    assert detect("Call 9876543210, ID 2345 6789 0124") == [
        {"type": "PHONE", "text": "9876543210", "start": 5, "end": 15},
        {
            "type": "AADHAAR",
            "text": "2345 6789 0124",
            "start": 20,
            "end": 34,
            "checksum_valid": True,
        },
    ]
