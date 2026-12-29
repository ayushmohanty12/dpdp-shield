"""Find emails, Indian mobile numbers, PAN-format codes and UPI IDs in text."""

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

# The last part rejects emails: the text after must not continue like ".com"
UPI_PATTERN = r"[A-Za-z0-9._-]+@[A-Za-z][A-Za-z0-9]+(?![A-Za-z0-9.-]*\.[A-Za-z]{2,})"


def find_emails(text):
    """Return a list of findings, one for each email in the text."""
    findings = []
    for match in re.finditer(EMAIL_PATTERN, text):
        finding = {
            "type": "EMAIL",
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
            "type": "PHONE",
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


def find_upi_ids(text):
    """Return a list of findings, one for each UPI ID in the text."""
    findings = []
    for match in re.finditer(UPI_PATTERN, text):
        finding = {
            "type": "UPI_ID",
            "text": match.group(),
            "start": match.start(),
            "end": match.end(),
        }
        findings.append(finding)
    return findings


def get_start(finding):
    """Return where a finding starts. Used for sorting."""
    return finding["start"]


def get_length(finding):
    """Return how many characters a finding covers. Used for sorting."""
    return finding["end"] - finding["start"]


def keep_longest(findings):
    """Where findings overlap, keep the longest one and drop the others."""
    kept = []
    for finding in sorted(findings, key=get_length, reverse=True):
        overlaps = False
        for other in kept:
            if finding["start"] < other["end"] and other["start"] < finding["end"]:
                overlaps = True
        if not overlaps:
            kept.append(finding)
    return kept


def detect(text):
    """Return emails, phones, PANs and UPI IDs, in the order they appear.

    Where findings overlap, only the longest one is returned.
    """
    findings = find_emails(text) + find_phones(text) + find_pans(text) + find_upi_ids(text)
    return sorted(keep_longest(findings), key=get_start)
