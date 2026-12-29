"""Find email addresses, Indian mobile numbers and PAN-format codes in text."""

import re

EMAIL_PATTERN = r"[A-Za-z0-9._%+-]+(?:'[A-Za-z0-9._%+-]+)*@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"

# Optional prefix: +91, 0091, 91 or 0, then an optional space or hyphen
PHONE_PREFIX = r"(?:(?:\+91|0091|91|0)[ -]?)?"

# The three ways the 10 digits can be grouped
PHONE_5_5 = r"[6-9][0-9]{4}[ -]?[0-9]{5}"               # 98765 43210 or 9876543210
PHONE_3_3_4 = r"[6-9][0-9]{2}[ -][0-9]{3}[ -][0-9]{4}"  # 987 654 3210
PHONE_4_3_3 = r"[6-9][0-9]{3}[ -][0-9]{3}[ -][0-9]{3}"  # 9876 543 210

# No digit just before, optional prefix, one of the layouts, no digit just after
PHONE_PATTERN = (
    r"(?<![0-9])"
    + PHONE_PREFIX
    + "(?:" + PHONE_5_5 + "|" + PHONE_3_3_4 + "|" + PHONE_4_3_3 + ")"
    + r"(?![0-9])"
)

PAN_PATTERN = r"(?<![A-Za-z0-9])[A-Za-z]{3}[ABCFGHJLPTabcfghjlpt][A-Za-z][0-9]{4}[A-Za-z](?![A-Za-z0-9])"


def find_emails(text):
    """Return a list of findings, one for each email in the text."""
    findings = []
    for match in re.finditer(EMAIL_PATTERN, text):
        finding = {
            "type": "email",
            "text": match.group(),
            "start": match.start(),
            "end": match.end(),
        }
        findings.append(finding)
    return findings


def find_phones(text):
    """Return a list of findings, one for each phone number in the text."""
    findings = []
    for match in re.finditer(PHONE_PATTERN, text):
        finding = {
            "type": "phone",
            "text": match.group(),
            "start": match.start(),
            "end": match.end(),
        }
        findings.append(finding)
    return findings


def find_pans(text):
    """Return a list of findings, one for each PAN-format code in the text."""
    findings = []
    for match in re.finditer(PAN_PATTERN, text):
        finding = {
            "type": "PAN",
            "text": match.group(),
            "start": match.start(),
            "end": match.end(),
        }
        findings.append(finding)
    return findings


def get_start(finding):
    """Return where a finding starts. Used for sorting."""
    return finding["start"]


def detect(text):
    """Return all emails, phones and PANs, in the order they appear in the text."""
    findings = find_emails(text) + find_phones(text) + find_pans(text)
    return sorted(findings, key=get_start)
