"""Tests for the name checkbox in app.py. All personal data here is made up."""

import sys

import pytest
from streamlit.testing.v1 import AppTest

NAME_TEXT = "Riya Sharma lives in Mumbai."
NAME_AND_PHONE_TEXT = "Riya Sharma lives in Mumbai. Her phone number is 9000012345."


def open_page():
    """Run app.py without a browser and return the page."""
    # The first scan with names loads the model, so allow more than the usual 3 seconds
    page = AppTest.from_file("app.py", default_timeout=60).run()
    assert not page.exception
    return page


def scan(text, choice, find_names):
    """Fill in the form, click Scan and return the page."""
    page = open_page()
    page.text_area[0].set_value(text)
    page.radio[0].set_value(choice)
    page.checkbox[0].set_value(find_names)
    page.button[0].click().run()
    assert not page.exception
    return page


# ---------- Unchecked ----------

def test_checkbox_starts_unchecked_with_a_note():
    page = open_page()
    assert page.checkbox[0].label == "Detect names (experimental, less reliable)"
    assert page.checkbox[0].value is False
    assert page.caption[0].value == "The model missed about half the names in our small tests."


def test_unchecked_does_not_call_detect_with_names(monkeypatch):
    calls = []

    def fake_detect_with_names(text):
        calls.append(text)
        return []

    monkeypatch.setattr("ner.detect_with_names", fake_detect_with_names)
    page = scan(NAME_AND_PHONE_TEXT, "Mask", find_names=False)
    assert calls == []
    assert page.code[0].value == "Riya Sharma lives in Mumbai. Her phone number is ********45."


def test_unchecked_does_not_import_ner(monkeypatch):
    # Another test may have imported ner already, so make Python forget it for this test
    monkeypatch.delitem(sys.modules, "ner", raising=False)
    page = scan(NAME_AND_PHONE_TEXT, "Mask", find_names=False)
    assert page.code[0].value == "Riya Sharma lives in Mumbai. Her phone number is ********45."
    assert "ner" not in sys.modules


# ---------- Checked (the real model) ----------

@pytest.mark.parametrize("choice, expected", [
    ("Redact", "[PERSON] lives in Mumbai."),
    ("Mask", "R*** S***** lives in Mumbai."),
])
def test_checked_hides_a_name(choice, expected):
    page = scan(NAME_TEXT, choice, find_names=True)
    assert page.code[0].value == expected


def test_checked_finds_a_name_alongside_a_phone():
    page = scan(NAME_AND_PHONE_TEXT, "Mask", find_names=True)
    assert page.dataframe[0].value.to_dict("records") == [
        {"Type": "PERSON", "Matched text": "Riya Sharma"},
        {"Type": "PHONE", "Matched text": "9000012345"},
    ]
    assert page.code[0].value == "R*** S***** lives in Mumbai. Her phone number is ********45."
