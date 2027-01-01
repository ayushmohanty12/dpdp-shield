"""Tests for ner.py and the PERSON overlap rule. All personal data here is made up."""

import pytest

import ner
from detector import merge_overlaps


def make_finding(text, type_name, start, end):
    """Return a hand-written finding, so these tests do not need the model."""
    return {"type": type_name, "text": text[start:end], "start": start, "end": end}


# ---------- Overlap rule (no model) ----------

@pytest.mark.parametrize("text, places, expected_type", [
    # A short phone inside a longer name
    ("Riya 9000012345 Sharma", [("PERSON", 0, 22), ("PHONE", 5, 15)], "PHONE"),
    # A name that runs into an email
    ("Riya riya@example.com", [("PERSON", 0, 9), ("EMAIL", 5, 21)], "EMAIL"),
    # The name is the longest, but the UPI ID is the longest of the others
    (
        "Riya 98765 43210@okhdfcbank",
        [("PERSON", 0, 27), ("PHONE", 5, 16), ("UPI_ID", 11, 27)],
        "UPI_ID",
    ),
    # Only names
    ("Riya Sharma Rao", [("PERSON", 0, 11), ("PERSON", 5, 15)], "PERSON"),
])
def test_person_gives_the_type_only_when_nothing_else_does(text, places, expected_type):
    findings = [make_finding(text, *place) for place in places]
    assert merge_overlaps(text, findings) == [
        {"type": expected_type, "text": text, "start": 0, "end": len(text)},
    ]


def test_person_that_only_touches_a_phone_stays_separate():
    text = "Riya9000012345"
    findings = [make_finding(text, "PERSON", 0, 4), make_finding(text, "PHONE", 4, 14)]
    assert merge_overlaps(text, findings) == findings


# ---------- Combining with detect() (no model) ----------

def test_detect_with_names_combines_names_and_other_findings(monkeypatch):
    text = "Call 9000012345 and ask for Riya"
    person = make_finding(text, "PERSON", 28, 32)
    monkeypatch.setattr(ner, "find_persons", lambda text: [person])
    assert ner.detect_with_names(text) == [
        {"type": "PHONE", "text": "9000012345", "start": 5, "end": 15},
        {"type": "PERSON", "text": "Riya", "start": 28, "end": 32},
    ]


# ---------- The real model ----------

def test_model_finds_a_name_and_is_loaded_only_once():
    assert ner.find_persons("Riya Sharma lives in Mumbai.") == [
        {"type": "PERSON", "text": "Riya Sharma", "start": 0, "end": 11},
    ]
    assert ner.load_model() is ner.load_model()
