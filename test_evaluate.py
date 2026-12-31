"""Tests for evaluate.py. All answers were worked out by hand, using made-up data."""

import json

import pytest

from evaluate import (
    DATA_PATH,
    add_to_confusion,
    evaluate,
    format_score,
    get_coverage,
    get_scores,
    load_sentences,
    locate_expected,
    main,
    match_findings,
    print_report,
)


def make_item(type_name, start, end):
    """Return a small made-up item. Its text does not matter in these tests."""
    return {"type": type_name, "text": "x" * (end - start), "start": start, "end": end}


# ---------- Scores ----------

def test_scores_worked_out_by_hand():
    # precision = 3 / 5, recall = 3 / 4, F1 = 6 / 9
    scores = [format_score(score) for score in get_scores(3, 2, 1)]
    assert scores == ["0.60", "0.75", "0.67"]


@pytest.mark.parametrize("tp, fp, fn, expected", [
    (0, 0, 0, ["n/a", "n/a", "n/a"]),    # nothing expected, nothing found
    (0, 0, 2, ["n/a", "0.00", "0.00"]),  # nothing found
    (0, 2, 0, ["0.00", "n/a", "0.00"]),  # nothing expected
])
def test_scores_never_divide_by_zero(tp, fp, fn, expected):
    assert [format_score(score) for score in get_scores(tp, fp, fn)] == expected


# ---------- Finding the expected items ----------

def test_locate_expected_gives_positions_and_skips_person():
    sentence = {
        "id": 1,
        "text": "Riya: 9000012345",
        "expected": [
            {"type": "PERSON", "text": "Riya"},
            {"type": "PHONE", "text": "9000012345"},
        ],
    }
    assert locate_expected(sentence) == [
        {"type": "PHONE", "text": "9000012345", "start": 6, "end": 16},
    ]


def test_locate_expected_matches_the_next_occurrence_of_a_repeated_value():
    label = {"type": "PHONE", "text": "9000012345"}
    sentence = {"id": 1, "text": "9000012345 or 9000012345", "expected": [label, label]}
    positions = [(item["start"], item["end"]) for item in locate_expected(sentence)]
    assert positions == [(0, 10), (14, 24)]


@pytest.mark.parametrize("text", [
    "Hello there",      # the value is not there at all
    "Call 9000012345",  # it is there once, but expected twice
])
def test_locate_expected_stops_when_text_is_not_found(text):
    label = {"type": "PHONE", "text": "9000012345"}
    sentence = {"id": 7, "text": text, "expected": [label, label]}
    with pytest.raises(ValueError, match="Sentence 7: could not find PHONE text '9000012345'"):
        locate_expected(sentence)


# ---------- Matching ----------

def test_match_findings_with_3_tp_2_fp_1_fn():
    expected = [
        make_item("PHONE", 0, 10),
        make_item("EMAIL", 20, 30),
        make_item("PAN", 40, 50),
        make_item("UPI_ID", 60, 70),  # never found
    ]
    findings = [
        make_item("PHONE", 0, 10),
        make_item("EMAIL", 20, 30),
        make_item("PAN", 40, 50),
        make_item("PHONE", 80, 90),    # not expected
        make_item("PHONE", 100, 110),  # not expected
    ]
    tp, fp, fn = match_findings(expected, findings)
    assert (len(tp), len(fp), len(fn)) == (3, 2, 1)

    scores = [format_score(score) for score in get_scores(len(tp), len(fp), len(fn))]
    assert scores == ["0.60", "0.75", "0.67"]


@pytest.mark.parametrize("finding", [
    make_item("UPI_ID", 0, 10),  # wrong type
    make_item("PHONE", 1, 10),   # wrong start
    make_item("PHONE", 0, 9),    # wrong end
])
def test_a_finding_that_is_not_exact_is_one_fp_and_one_fn(finding):
    expected = [make_item("PHONE", 0, 10)]
    assert match_findings(expected, [finding]) == ([], [finding], expected)


def test_an_expected_item_is_matched_only_once():
    item = make_item("PHONE", 0, 10)
    tp, fp, fn = match_findings([item], [item, item])
    assert (len(tp), len(fp), len(fn)) == (1, 1, 0)


# ---------- Confusion table ----------

def test_confusion_table():
    expected = [
        make_item("PHONE", 0, 10),
        make_item("AADHAAR", 20, 32),
        make_item("PAN", 40, 50),
    ]
    findings = [
        make_item("PHONE", 2, 10),   # right type, overlaps the first item
        make_item("PHONE", 20, 32),  # wrong type for the second item
        make_item("EMAIL", 50, 60),  # only touches the third item
    ]
    confusion = {}
    add_to_confusion(confusion, expected, findings)
    assert confusion == {
        ("PHONE", "PHONE"): 1,
        ("AADHAAR", "PHONE"): 1,
        ("PAN", "MISSED"): 1,
        ("FALSE ALARM", "EMAIL"): 1,
    }


# ---------- Coverage ----------

@pytest.mark.parametrize("findings, expected", [
    ([], "none"),
    ([make_item("PHONE", 10, 15)], "none"),    # only touches the item
    ([make_item("PHONE", 4, 10)], "partial"),
    ([make_item("UPI_ID", 0, 12)], "full"),    # the type does not matter
    ([make_item("PHONE", 0, 5), make_item("EMAIL", 5, 10)], "full"),  # two together
])
def test_coverage(findings, expected):
    assert get_coverage(make_item("PHONE", 0, 10), findings) == expected


# ---------- Everything together ----------

def test_evaluate_and_report_on_two_small_sentences(capsys):
    sentences = [
        {
            "id": 1,
            "text": "Call 9000012345",
            "expected": [{"type": "PHONE", "text": "9000012345"}],
        },
        {
            "id": 2,
            "text": "Order 9000012345, call 90000..12345",
            "expected": [{"type": "PHONE", "text": "90000..12345"}],
        },
    ]
    results = evaluate(sentences)
    assert results["counts"]["PHONE"] == {"tp": 1, "fp": 1, "fn": 1}
    assert results["confusion"] == {
        ("PHONE", "PHONE"): 1,
        ("PHONE", "MISSED"): 1,
        ("FALSE ALARM", "PHONE"): 1,
    }
    assert results["coverage"] == {"full": 1, "partial": 0, "none": 1}
    assert results["mistakes"] == [
        (2, "FP", "PHONE", "9000012345"),
        (2, "FN", "PHONE", "90000..12345"),
    ]

    print_report(results)
    printed = capsys.readouterr().out
    assert "Fully uncovered:  1" in printed
    assert "Sentence 2: FN PHONE '90000..12345'" in printed


# ---------- Command line ----------

def test_main_uses_the_default_file_without_an_argument(monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["evaluate.py"])
    main()
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "File: test_data.json"
    assert lines[1] == f"Sentences evaluated: {len(load_sentences(DATA_PATH))}"
    assert "SCORES" in lines


def test_main_uses_the_file_given_as_an_argument(monkeypatch, capsys, tmp_path):
    sentences = [
        {
            "id": 1,
            "text": "Call 9000012345",
            "expected": [{"type": "PHONE", "text": "9000012345"}],
        },
        {"id": 2, "text": "Order 9000012345", "expected": []},
    ]
    path = tmp_path / "small_data.json"
    path.write_text(json.dumps(sentences), encoding="utf-8")

    monkeypatch.setattr("sys.argv", ["evaluate.py", str(path)])
    main()
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "File: small_data.json"
    assert lines[1] == "Sentences evaluated: 2"

    # 1 TP, 1 FP, 0 FN: precision = 1 / 2, recall = 1 / 1, F1 = 2 / 3
    overall = [line.split() for line in lines if line.startswith("OVERALL")]
    assert overall == [["OVERALL", "1", "1", "0", "0.50", "1.00", "0.67"]]
