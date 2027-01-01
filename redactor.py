"""Hide personal data in text, using the findings from detector.detect()."""

import unicodedata

from detector import get_start

# How many letters or digits stay visible at the end of each type
VISIBLE_AT_END = {
    "PHONE": 2,
    "AADHAAR": 4,
    "PAN": 2,
}


def redact(text, findings):
    """Return the text with each finding replaced by its type, such as [PHONE]."""
    for finding in sorted(findings, key=get_start, reverse=True):
        replacement = "[" + finding["type"] + "]"
        text = text[:finding["start"]] + replacement + text[finding["end"]:]
    return text


def mask(text, findings):
    """Return the text with each finding partly hidden by * characters."""
    for finding in sorted(findings, key=get_start, reverse=True):
        replacement = mask_finding(finding)
        text = text[:finding["start"]] + replacement + text[finding["end"]:]
    return text


def mask_finding(finding):
    """Return the masked version of one finding, using the rule for its type."""
    found_text = finding["text"]
    if finding["type"] == "PERSON":
        return mask_name(found_text)
    if finding["type"] in ("EMAIL", "UPI_ID"):
        # Use the last @, so nothing before it is shown except the first character
        at_position = found_text.rfind("@")
        return found_text[0] + "***" + found_text[at_position:]
    return hide_all_but_last(found_text, VISIBLE_AT_END[finding["type"]])


def mask_name(name):
    """Keep the first character of each name part and replace the rest with *.

    Spaces and punctuation are kept, and a new name part starts after them.
    """
    result = ""
    at_part_start = True
    for character in name:
        category = unicodedata.category(character)
        if character.isspace() or category.startswith("P"):  # P: punctuation
            result = result + character
            at_part_start = True
        elif at_part_start and not category.startswith("M"):  # M: combining mark
            result = result + character
            at_part_start = False
        else:
            result = result + "*"
    return result


def hide_all_but_last(text, keep):
    """Replace letters and digits with *, except the last few.

    Spaces and punctuation are not changed.
    """
    result = ""
    count = 0
    for character in reversed(text):
        if character.isalnum():
            count = count + 1
            if count > keep:
                character = "*"
        result = character + result
    return result
