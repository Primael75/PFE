"""Calibration (EF-16): temperature, reliability, threshold, halves. No PyTorch."""

import math
import random

import pytest

from agritech.diagnosis.calibration import (
    choose_threshold,
    confidence_and_correct,
    coverage,
    fit_temperature,
    reliability,
    softmax,
    split_halves,
)
from agritech.diagnosis.diagnosis import UNCERTAIN, decide


def test_softmax_sums_to_one_and_keeps_the_predicted_class():
    scores = [2.0, -1.0, 0.5]
    for t in (0.5, 1.0, 3.0):
        probs = softmax(scores, t)
        assert sum(probs) == pytest.approx(1.0)
        assert max(range(3), key=probs.__getitem__) == 0


def test_higher_temperature_lowers_confidence():
    scores = [2.0, -1.0, 0.5]
    assert softmax(scores, 2.0)[0] < softmax(scores, 1.0)[0] < softmax(scores, 0.5)[0]


def test_fit_temperature_finds_an_overconfident_model():
    # Labels follow sigmoid(z), but the model's scores are 4 times too large:
    # the right temperature is about 4.
    rng = random.Random(0)
    logits, labels = [], []
    for _ in range(4000):
        z = rng.uniform(-3, 3)
        label = 0 if rng.random() < 1 / (1 + math.exp(-z)) else 1
        logits.append([4 * z, 0.0])
        labels.append(label)
    assert fit_temperature(logits, labels) == pytest.approx(4.0, rel=0.15)


def test_reliability_counts_every_photo_and_is_zero_when_honest():
    pairs = [(0.75, True)] * 3 + [(0.75, False)]
    rows, ece = reliability(pairs)
    assert sum(r["photos"] for r in rows) == 4
    assert ece == pytest.approx(0.0)


def test_reliability_measures_overconfidence():
    pairs = [(0.95, True), (0.95, False)]  # says 95 %, right 50 %
    _, ece = reliability(pairs)
    assert ece == pytest.approx(0.45)


def test_threshold_is_the_lowest_that_reaches_the_target():
    pairs = [(0.9, True), (0.8, True), (0.7, False), (0.6, True), (0.5, False)]
    # >= 0.6: 3 right out of 4 = 75 %; >= 0.5: 3 out of 5 = 60 %.
    assert choose_threshold(pairs, target=0.75) == 0.6


def test_threshold_keeps_equal_confidences_together():
    pairs = [(0.9, True), (0.7, True), (0.7, False), (0.7, False)]
    # >= 0.7 is 1 + 1 right out of 4: the 0.7 photos cannot be split.
    assert choose_threshold(pairs, target=0.6) == 0.9


def test_no_threshold_when_the_target_is_out_of_reach():
    assert choose_threshold([(0.9, False), (0.8, False)], target=0.9) is None


def test_coverage_uses_the_same_rule_as_decide():
    threshold = 0.6
    pairs = [(0.9, True), (0.6, True), (0.59, False)]
    result = coverage(pairs, threshold)
    assert result["diagnoses_given"] == 2
    assert result["accuracy_given"] == 1.0
    assert result["share_uncertain"] == pytest.approx(1 / 3, abs=1e-4)
    # decide() gives a diagnosis at the threshold and abstains just below it.
    assert decide({"maize_healthy": 0.6, "maize_leaf_spot": 0.4}, threshold)[0] == (
        "maize_healthy"
    )
    assert decide({"maize_healthy": 0.59, "maize_leaf_spot": 0.41}, threshold)[0] == (
        UNCERTAIN
    )


def test_confidence_and_correct_flags_wrong_answers():
    pairs = confidence_and_correct([[3.0, 0.0], [0.0, 3.0]], [0, 0], 1.0)
    assert pairs[0][1] is True and pairs[1][1] is False
    assert pairs[0][0] == pytest.approx(softmax([3.0, 0.0])[0])


def _rows():
    rows = []
    for label in ("a", "b", "c"):
        for g in range(10):
            for k in range(3):  # 3 near-duplicates per group
                rows.append(
                    {
                        "path": f"{label}/{g}_{k}.jpg",
                        "label": label,
                        "cluster": f"{label}{g}",
                    }
                )
    return rows


def test_halves_cover_all_rows_without_overlap():
    rows = _rows()
    fit, check = split_halves(rows)
    assert sorted(fit + check) == list(range(len(rows)))
    assert not set(fit) & set(check)


def test_halves_keep_near_duplicate_groups_whole_and_every_class():
    rows = _rows()
    fit, check = split_halves(rows)
    fit_groups = {rows[i]["cluster"] for i in fit}
    check_groups = {rows[i]["cluster"] for i in check}
    assert not fit_groups & check_groups
    assert (
        {rows[i]["label"] for i in fit}
        == {rows[i]["label"] for i in check}
        == {"a", "b", "c"}
    )


def test_halves_are_reproducible():
    rows = _rows()
    assert split_halves(rows, seed=42) == split_halves(rows, seed=42)
