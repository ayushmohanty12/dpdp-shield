"""Find people's names with a spaCy model, and combine them with detector.detect()."""

from functools import cache

import spacy

from detector import detect, merge_overlaps


@cache
def load_model():
    """Return the spaCy model. It is loaded only the first time."""
    return spacy.load("en_core_web_sm")


def find_persons(text):
    """Return a list of findings, one for each name the model finds."""
    model = load_model()
    findings = []
    for entity in model(text).ents:
        if entity.label_ == "PERSON":
            finding = {
                "type": "PERSON",
                "text": entity.text,
                "start": entity.start_char,
                "end": entity.end_char,
            }
            findings.append(finding)
    return findings


def detect_with_names(text):
    """Return everything detect() finds, plus names, in the order they appear."""
    return merge_overlaps(text, detect(text) + find_persons(text))
