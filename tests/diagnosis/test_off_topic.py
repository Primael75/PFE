"""Off-topic count (EF-16, CA-05), with a fake classifier: no PyTorch."""

from agritech.diagnosis.diagnosis import OFF_TOPIC, OFF_TOPIC_CLASS, UNCERTAIN
from agritech.diagnosis.off_topic import (
    FALSE_DIAGNOSIS,
    UNREADABLE,
    fingerprint,
    list_images,
    measure_one,
    outcome,
    summarise,
    summary_markdown,
)


class FakeClassifier:
    """Gives fixed probabilities; b"broken" is an unreadable photo."""

    name = "fake"
    threshold = 0.65

    def __init__(self, probabilities):
        self._probabilities = probabilities

    def probabilities(self, photo: bytes):
        return None if photo == b"broken" else self._probabilities


def test_a_disease_name_is_a_false_diagnosis():
    assert outcome("cassava_mosaic") == FALSE_DIAGNOSIS
    assert outcome(UNCERTAIN) == UNCERTAIN
    assert outcome(OFF_TOPIC) == OFF_TOPIC


def test_measure_one_follows_decide():
    sure = FakeClassifier({"cassava_mosaic": 0.9, "maize_healthy": 0.1})
    unsure = FakeClassifier({"cassava_mosaic": 0.5, "maize_healthy": 0.5})
    off = FakeClassifier({OFF_TOPIC_CLASS: 0.7, "maize_healthy": 0.3})
    assert measure_one(sure, b"x")["outcome"] == FALSE_DIAGNOSIS
    assert measure_one(unsure, b"x")["outcome"] == UNCERTAIN
    assert measure_one(off, b"x")["outcome"] == OFF_TOPIC
    assert measure_one(sure, b"broken")["outcome"] == UNREADABLE


def _row(category, name, result):
    return {"category": category, "file": name, "sha256": name * 2, **result}


def test_summary_counts_and_verdict():
    rows = [
        _row("soil", "a.jpg", {"outcome": UNCERTAIN, "answer": UNCERTAIN}),
        _row("hand", "b.jpg", {"outcome": FALSE_DIAGNOSIS, "answer": "maize_healthy"}),
        _row("hand", "c.jpg", {"outcome": OFF_TOPIC, "answer": OFF_TOPIC}),
    ]
    for r in rows:
        r["confidence"] = 0.7
    summary = summarise(rows, max_false=0)
    assert summary["photos"] == 3
    assert summary["false_diagnoses"] == 1
    assert summary["per_category"]["hand"] == {FALSE_DIAGNOSIS: 1, OFF_TOPIC: 1}
    assert summary["meets_ca05"] is False
    assert summary["false_diagnosis_photos"][0]["photo"] == "hand/b.jpg"
    assert "| **Total** | **3** | **1** |" in summary_markdown(summary)
    assert summarise(rows, max_false=1)["meets_ca05"] is True


def test_list_images_uses_sub_folders_as_categories(tmp_path):
    (tmp_path / "soil").mkdir()
    (tmp_path / "hand").mkdir()
    (tmp_path / "soil" / "s1.JPG").write_bytes(b"1")
    (tmp_path / "hand" / "h1.png").write_bytes(b"2")
    (tmp_path / "hand" / "notes.txt").write_text("not an image")
    found = list_images(tmp_path)
    assert [(c, p.name) for c, p in found] == [("hand", "h1.png"), ("soil", "s1.JPG")]


def test_fingerprint_changes_when_a_photo_changes():
    rows = [{"category": "soil", "file": "a.jpg", "sha256": "1"}]
    edited = [{"category": "soil", "file": "a.jpg", "sha256": "2"}]
    assert fingerprint(rows) == fingerprint(list(rows))
    assert fingerprint(rows) != fingerprint(edited)
