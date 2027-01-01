"""Tests for redactor.py. All personal data here is made up."""

import pytest

from detector import detect
from redactor import mask, mask_name, redact


# ---------- One finding ----------

@pytest.mark.parametrize("text, expected", [
    ("Call 9876543210 now", "Call [PHONE] now"),
    ("ID 2345 6789 0124.", "ID [AADHAAR]."),
    ("PAN: AAAPZ0000A", "PAN: [PAN]"),
    ("Mail riya@example.com.", "Mail [EMAIL]."),
    ("Pay riya.k@okaxis.", "Pay [UPI_ID]."),
])
def test_redact_each_type(text, expected):
    assert redact(text, detect(text)) == expected


@pytest.mark.parametrize("text, expected", [
    ("Call 9876543210 now", "Call ********10 now"),
    ("Call +91 98765-43210 now", "Call +** *****-***10 now"),
    ("ID 234567890124.", "ID ********0124."),
    ("ID 2345-6789-0124.", "ID ****-****-0124."),
    ("PAN: AAAPZ0000A", "PAN: ********0A"),
    ("Mail riya@example.com.", "Mail r***@example.com."),
    ("Mail o'brien@example.com.", "Mail o***@example.com."),
    ("Pay riya.k@okaxis.", "Pay r***@okaxis."),
])
def test_mask_each_type(text, expected):
    assert mask(text, detect(text)) == expected


# ---------- Several findings ----------

SEVERAL = "Call 98765 43210, PAN AAAPZ0000A, ID 2345 6789 0124, UPI riya.k@okaxis, mail riya@example.com."


def test_redact_several_findings():
    expected = "Call [PHONE], PAN [PAN], ID [AADHAAR], UPI [UPI_ID], mail [EMAIL]."
    assert redact(SEVERAL, detect(SEVERAL)) == expected


def test_mask_several_findings():
    expected = "Call ***** ***10, PAN ********0A, ID **** **** 0124, UPI r***@okaxis, mail r***@example.com."
    assert mask(SEVERAL, detect(SEVERAL)) == expected


def test_findings_that_only_touch():
    text = "riya@example.com9876543210"
    findings = detect(text)
    assert redact(text, findings) == "[EMAIL][PHONE]"
    assert mask(text, findings) == "r***@example.com********10"


# ---------- Overlapping findings ----------

@pytest.mark.parametrize("text, redacted, masked", [
    ("2345 6789 0124@example.com", "[EMAIL]", "2***@example.com"),
    ("+91 98765 43210@ybl", "[PHONE]", "+** ***** *****@*bl"),
    ("aa@bb@example.com", "[EMAIL]", "a***@example.com"),  # uses the last @
])
def test_overlaps_leave_nothing_uncovered(text, redacted, masked):
    findings = detect(text)
    assert redact(text, findings) == redacted
    assert mask(text, findings) == masked


# ---------- Text that should not change ----------

@pytest.mark.parametrize("text", ["Hello there", ""])
def test_text_with_no_findings_is_unchanged(text):
    findings = detect(text)
    assert findings == []
    assert redact(text, findings) == text
    assert mask(text, findings) == text


def test_hindi_text_around_a_finding_is_unchanged():
    text = "नमस्ते 9876543210 जी"
    findings = detect(text)
    assert redact(text, findings) == "नमस्ते [PHONE] जी"
    assert mask(text, findings) == "नमस्ते ********10 जी"


# ---------- Names (hand-written findings, so spaCy is not needed) ----------

@pytest.mark.parametrize("name, expected", [
    ("Priya Nair", "P**** N***"),
    ("A. K. Sharma", "A. K. S*****"),
    ("Anne-Marie", "A***-M****"),
    ("O'Brien", "O'B****"),
    ("प्रिया", "प*****"),  # 3 letters and 3 combining marks
])
def test_mask_name(name, expected):
    assert mask_name(name) == expected


def test_name_inside_a_sentence():
    text = "Please ask Priya Nair to call."
    findings = [{"type": "PERSON", "text": "Priya Nair", "start": 11, "end": 21}]
    assert redact(text, findings) == "Please ask [PERSON] to call."
    assert mask(text, findings) == "Please ask P**** N*** to call."


def test_name_beside_a_phone_number():
    text = "Priya Nair 9000012345"
    findings = [
        {"type": "PERSON", "text": "Priya Nair", "start": 0, "end": 10},
        {"type": "PHONE", "text": "9000012345", "start": 11, "end": 21},
    ]
    assert redact(text, findings) == "[PERSON] [PHONE]"
    assert mask(text, findings) == "P**** N*** ********45"
