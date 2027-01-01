"""Find emails, Indian mobile numbers, PAN and Aadhaar formats and UPI IDs in text."""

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

# 12 digits together
AADHAAR_TOGETHER = r"[2-9][0-9]{11}"

# 4-4-4 with the same gap twice, and no other group of 4 digits beside it
AADHAAR_GROUPED = (
    r"(?<!\b[0-9]{4}[ -])"
    r"[2-9][0-9]{3}([ -])[0-9]{4}\1[0-9]{4}"
    r"(?![ -][0-9]{4}\b)"
)

# No digit just before, one of the two layouts, no digit just after
AADHAAR_PATTERN = r"(?<![0-9])(?:" + AADHAAR_TOGETHER + "|" + AADHAAR_GROUPED + r")(?![0-9])"

# Fixed lookup tables from the Verhoeff checksum method
VERHOEFF_MULTIPLY = [
    [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
    [1, 2, 3, 4, 0, 6, 7, 8, 9, 5],
    [2, 3, 4, 0, 1, 7, 8, 9, 5, 6],
    [3, 4, 0, 1, 2, 8, 9, 5, 6, 7],
    [4, 0, 1, 2, 3, 9, 5, 6, 7, 8],
    [5, 9, 8, 7, 6, 0, 4, 3, 2, 1],
    [6, 5, 9, 8, 7, 1, 0, 4, 3, 2],
    [7, 6, 5, 9, 8, 2, 1, 0, 4, 3],
    [8, 7, 6, 5, 9, 3, 2, 1, 0, 4],
    [9, 8, 7, 6, 5, 4, 3, 2, 1, 0],
]

VERHOEFF_PERMUTE = [
    [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
    [1, 5, 7, 6, 2, 8, 3, 0, 9, 4],
    [5, 8, 0, 3, 7, 9, 6, 1, 4, 2],
    [8, 9, 1, 6, 0, 4, 3, 5, 2, 7],
    [9, 4, 5, 3, 1, 2, 6, 8, 7, 0],
    [4, 2, 8, 6, 5, 7, 3, 9, 0, 1],
    [2, 7, 9, 3, 8, 0, 6, 4, 1, 5],
    [7, 0, 4, 6, 9, 1, 3, 2, 5, 8],
]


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


def is_verhoeff_valid(digits):
    """Return True if the digits pass the Verhoeff checksum."""
    check = 0
    for position, digit in enumerate(reversed(digits)):
        changed_digit = VERHOEFF_PERMUTE[position % 8][int(digit)]
        check = VERHOEFF_MULTIPLY[check][changed_digit]
    return check == 0


def find_aadhaar(text):
    """Return a list of findings, one for each Aadhaar-format number in the text."""
    findings = []
    for match in re.finditer(AADHAAR_PATTERN, text):
        digits = match.group().replace(" ", "").replace("-", "")
        finding = {
            "type": "AADHAAR",
            "text": match.group(),
            "start": match.start(),
            "end": match.end(),
            "checksum_valid": is_verhoeff_valid(digits),
        }
        findings.append(finding)
    return findings


def get_start(finding):
    """Return where a finding starts. Used for sorting."""
    return finding["start"]


def get_length(finding):
    """Return how many characters a finding covers. Used for sorting."""
    return finding["end"] - finding["start"]


def choose_aadhaar_or_phone(findings):
    """Where an AADHAAR and a PHONE cover exactly the same text, drop one of them.

    Keep the AADHAAR if its checksum is valid, otherwise keep the PHONE.
    """
    dropped = []
    for aadhaar in findings:
        for phone in findings:
            right_types = aadhaar["type"] == "AADHAAR" and phone["type"] == "PHONE"
            same_text = aadhaar["start"] == phone["start"] and aadhaar["end"] == phone["end"]
            if right_types and same_text:
                if aadhaar["checksum_valid"]:
                    dropped.append(phone)
                else:
                    dropped.append(aadhaar)
    return [finding for finding in findings if finding not in dropped]


def merge_overlaps(text, findings):
    """Join overlapping findings into one that covers them all.

    The longest finding that is not a PERSON gives the type. PERSON is used
    only when the group has nothing else.
    """
    # Put findings that overlap into the same group
    groups = []
    group_end = 0
    for finding in sorted(findings, key=get_start):
        if groups and finding["start"] < group_end:
            groups[-1].append(finding)
            group_end = max(group_end, finding["end"])
        else:
            groups.append([finding])
            group_end = finding["end"]

    # Turn each group into one finding, stretched to cover the whole group
    merged = []
    for group in groups:
        others = [finding for finding in group if finding["type"] != "PERSON"]
        longest = max(others or group, key=get_length).copy()
        longest["start"] = min(finding["start"] for finding in group)
        longest["end"] = max(finding["end"] for finding in group)
        longest["text"] = text[longest["start"]:longest["end"]]
        merged.append(longest)
    return merged


def detect(text):
    """Return emails, phones, PANs, UPI IDs and Aadhaar numbers, in the order they appear.

    Overlapping findings are joined into one, with the type of the longest.
    """
    findings = find_emails(text) + find_phones(text) + find_pans(text)
    findings = findings + find_upi_ids(text) + find_aadhaar(text)
    findings = choose_aadhaar_or_phone(findings)
    return merge_overlaps(text, findings)
