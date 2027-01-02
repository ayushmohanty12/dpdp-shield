"""Measure how well the detector does on the labelled test sentences."""

import argparse
import json
from pathlib import Path

from detector import detect

DATA_PATH = Path(__file__).parent / "data" / "test_data.json"

TYPES = ["PHONE", "EMAIL", "PAN", "AADHAAR", "UPI_ID"]


def load_sentences(path):
    """Return the list of labelled sentences from a JSON file."""
    with open(path, encoding="utf-8") as file:
        return json.load(file)


def locate_expected(sentence, include_names=False):
    """Return the expected items with their start and end.

    PERSON is skipped unless include_names is True.
    """
    items = []
    search_from = {}  # for each value: where to start looking for its next occurrence
    for label in sentence["expected"]:
        if label["type"] == "PERSON" and not include_names:
            continue
        value = label["text"]
        start = sentence["text"].find(value, search_from.get(value, 0))
        if start == -1:
            raise ValueError(
                f"Sentence {sentence['id']}: could not find {label['type']} text {value!r}"
            )
        end = start + len(value)
        search_from[value] = end
        items.append({"type": label["type"], "text": value, "start": start, "end": end})
    return items


def match_findings(expected, findings):
    """Return three lists: true positives, false positives and false negatives.

    A true positive has the same type, start and end as an expected item.
    """
    true_positives = []
    false_positives = []
    unmatched = list(expected)
    for finding in findings:
        match = None
        for item in unmatched:
            same_type = item["type"] == finding["type"]
            same_place = item["start"] == finding["start"] and item["end"] == finding["end"]
            if same_type and same_place:
                match = item
                break
        if match is None:
            false_positives.append(finding)
        else:
            true_positives.append(finding)
            unmatched.remove(match)
    return true_positives, false_positives, unmatched


def divide(top, bottom):
    """Return top / bottom, or None when bottom is zero."""
    if bottom == 0:
        return None
    return top / bottom


def get_scores(tp, fp, fn):
    """Return precision, recall and F1. A score is None if it cannot be worked out."""
    precision = divide(tp, tp + fp)
    recall = divide(tp, tp + fn)
    f1 = divide(2 * tp, 2 * tp + fp + fn)
    return precision, recall, f1


def format_score(score):
    """Return a score with two decimals, or n/a when there is no score."""
    if score is None:
        return "n/a"
    return f"{score:.2f}"


def is_overlapping(first, second):
    """Return True if two items share at least one character."""
    return first["start"] < second["end"] and second["start"] < first["end"]


def add_to_confusion(confusion, expected, findings):
    """Add one sentence to the confusion table.

    The table is a dictionary. Each key is (expected type, detected type).
    """
    pairs = []
    for item in expected:
        overlapping = [finding for finding in findings if is_overlapping(item, finding)]
        for finding in overlapping:
            pairs.append((item["type"], finding["type"]))
        if not overlapping:
            pairs.append((item["type"], "MISSED"))
    for finding in findings:
        overlapping = [item for item in expected if is_overlapping(item, finding)]
        if not overlapping:
            pairs.append(("FALSE ALARM", finding["type"]))

    for pair in pairs:
        confusion[pair] = confusion.get(pair, 0) + 1


def get_coverage(item, findings):
    """Return "full", "partial" or "none": how much of the item the findings cover."""
    covered = 0
    for position in range(item["start"], item["end"]):
        if any(finding["start"] <= position < finding["end"] for finding in findings):
            covered = covered + 1
    if covered == 0:
        return "none"
    if covered == item["end"] - item["start"]:
        return "full"
    return "partial"


def evaluate(sentences, use_names=False):
    """Run the detector on every sentence and return all the results.

    With use_names, names are detected and scored too.
    """
    types = TYPES
    find = detect
    if use_names:
        from ner import detect_with_names  # imported here so spaCy loads only when needed
        types = TYPES + ["PERSON"]
        find = detect_with_names

    counts = {}
    for type_name in types:
        counts[type_name] = {"tp": 0, "fp": 0, "fn": 0}
    confusion = {}
    coverage = {"full": 0, "partial": 0, "none": 0}
    mistakes = []

    for sentence in sentences:
        expected = locate_expected(sentence, include_names=use_names)
        findings = find(sentence["text"])
        true_positives, false_positives, false_negatives = match_findings(expected, findings)

        for finding in true_positives:
            counts[finding["type"]]["tp"] += 1
        for finding in false_positives:
            counts[finding["type"]]["fp"] += 1
            mistakes.append((sentence["id"], "FP", finding["type"], finding["text"]))
        for item in false_negatives:
            counts[item["type"]]["fn"] += 1
            mistakes.append((sentence["id"], "FN", item["type"], item["text"]))

        add_to_confusion(confusion, expected, findings)
        for item in expected:
            coverage[get_coverage(item, findings)] += 1

    return {
        "counts": counts,
        "confusion": confusion,
        "coverage": coverage,
        "mistakes": mistakes,
    }


def print_score_row(name, tp, fp, fn):
    """Print one line of the scores table."""
    precision, recall, f1 = get_scores(tp, fp, fn)
    print(
        f"{name:<10}{tp:>5}{fp:>5}{fn:>5}"
        f"{format_score(precision):>11}{format_score(recall):>8}{format_score(f1):>6}"
    )


def print_total_row(name, counts, types):
    """Add up the counts of the given types and print one line of scores."""
    tp = sum(counts[type_name]["tp"] for type_name in types)
    fp = sum(counts[type_name]["fp"] for type_name in types)
    fn = sum(counts[type_name]["fn"] for type_name in types)
    print_score_row(name, tp, fp, fn)


def print_report(results):
    """Print the scores, confusion table, uncovered counts and mistakes."""
    counts = results["counts"]
    types = list(counts)  # the types that were scored

    print("SCORES")
    print(f"{'Type':<10}{'TP':>5}{'FP':>5}{'FN':>5}{'Precision':>11}{'Recall':>8}{'F1':>6}")
    for type_name in types:
        count = counts[type_name]
        print_score_row(type_name, count["tp"], count["fp"], count["fn"])
    if "PERSON" in types:
        print_total_row("RULE TYPES", counts, TYPES)
        print_total_row("ALL TYPES", counts, types)
    else:
        print_total_row("OVERALL", counts, types)

    print()
    print("CONFUSION TABLE (rows: expected, columns: detected, any overlap counts)")
    columns = types + ["MISSED"]
    print(f"{'':<12}" + "".join(f"{column:>9}" for column in columns))
    for row in types + ["FALSE ALARM"]:
        cells = ""
        for column in columns:
            if row == "FALSE ALARM" and column == "MISSED":
                cells += f"{'-':>9}"  # this combination cannot happen
            else:
                cells += f"{results['confusion'].get((row, column), 0):>9}"
        print(f"{row:<12}" + cells)

    print()
    print("EXPECTED ITEMS LEFT UNCOVERED")
    print(f"Fully uncovered:  {results['coverage']['none']}")
    print(f"Partly uncovered: {results['coverage']['partial']}")

    print()
    print("MISTAKES (FP: wrongly found, FN: missed or not matched exactly)")
    if not results["mistakes"]:
        print("None")
    for sentence_id, kind, type_name, text in results["mistakes"]:
        print(f"Sentence {sentence_id}: {kind} {type_name} {text!r}")


def main():
    """Evaluate the detector on a data file and print the report."""
    parser = argparse.ArgumentParser(description="Evaluate the DPDP Shield detector.")
    parser.add_argument("path", nargs="?", default=DATA_PATH, help="JSON data file to evaluate")
    parser.add_argument("--names", action="store_true", help="also detect and score names")
    options = parser.parse_args()
    path = options.path

    sentences = load_sentences(path)
    results = evaluate(sentences, use_names=options.names)
    print(f"File: {Path(path).name}")
    print(f"Sentences evaluated: {len(sentences)}")
    print()
    print_report(results)


if __name__ == "__main__":
    main()
