"""Find email addresses, Indian mobile numbers and PAN-format codes in text."""

import re

EMAIL_PATTERN = r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"

PHONE_PATTERN = r"(?<![0-9])(?:(?:\+91|91|0)[ -]?)?[6-9][0-9]{4}[ -]?[0-9]{5}(?![0-9])"

PAN_PATTERN = r"\b[A-Za-z]{3}[ABCFGHJLPTabcfghjlpt][A-Za-z][0-9]{4}[A-Za-z]\b"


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
