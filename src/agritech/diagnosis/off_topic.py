"""Count false diagnoses on off-topic photos (EF-16, CA-05).

An off-topic photo (soil, hand, object, another plant) must not get a disease
name: "uncertain" or "off_topic" are right answers, a disease name is a false
diagnosis. CA-05, frozen at J1: at most 5 false diagnoses on 100 photos.

The photos go through the same path as the diagnose_photo tool:
`TorchClassifier` (calibration included) then `diagnosis.decide`.

Photos are sorted in one sub-folder per category, out of Git:
    downloads/off-topic/soil/*.jpg
    downloads/off-topic/hand/*.jpg
    downloads/off-topic/object/*.jpg
    downloads/off-topic/other_plant/*.jpg

These photos only measure: never train or tune anything on them.

Example, from the repository root:
    uv run python -m agritech.diagnosis.off_topic \\
        --images downloads/off-topic --out-dir runs/off-topic

Writes, in --out-dir: results.csv (one row per photo), summary.json and
summary.md (counts per category, false diagnoses, verdict).
"""

import argparse
import csv
import hashlib
import json
import logging
from collections import Counter
from collections.abc import Sequence
from datetime import date
from pathlib import Path

from agritech.diagnosis.diagnosis import OFF_TOPIC, UNCERTAIN, Classifier, decide

logger = logging.getLogger(__name__)

MAX_FALSE_DIAGNOSES = 5  # CA-05, frozen at J1, for 100 photos
EXPECTED_PHOTOS = 100
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}

# Outcome of one photo.
FALSE_DIAGNOSIS = "false_diagnosis"
UNREADABLE = "unreadable"


def list_images(folder: Path) -> list[tuple[str, Path]]:
    """(category, path) for each image, the category being its sub-folder."""
    found = []
    for path in sorted(folder.rglob("*")):
        if path.is_file() and path.suffix.lower() in IMAGE_SUFFIXES:
            category = (
                path.relative_to(folder).parts[0] if path.parent != folder else ""
            )
            found.append((category, path))
    return found


def outcome(label: str) -> str:
    """What the tool's answer means for an off-topic photo."""
    if label in (UNCERTAIN, OFF_TOPIC):
        return label
    return FALSE_DIAGNOSIS


def measure_one(classifier: Classifier, photo: bytes) -> dict:
    """Run one photo as the tool does: probabilities, then decide."""
    probabilities = classifier.probabilities(photo)
    if probabilities is None:
        return {"outcome": UNREADABLE, "answer": "", "top_class": "", "confidence": ""}
    label, confidence = decide(probabilities, classifier.threshold)
    top_class = max(probabilities, key=probabilities.__getitem__)
    return {
        "outcome": outcome(label),
        "answer": label,
        "top_class": top_class,
        "confidence": round(confidence, 4),
    }


def fingerprint(rows: Sequence[dict]) -> str:
    """One hash for the whole set: adding, removing or editing a photo changes it."""
    lines = sorted(f"{r['category']}/{r['file']} {r['sha256']}" for r in rows)
    return hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest()


def summarise(rows: Sequence[dict], max_false: int = MAX_FALSE_DIAGNOSES) -> dict:
    """Counts per category and in total, false diagnoses, verdict against CA-05."""
    per_category: dict[str, Counter] = {}
    for r in rows:
        per_category.setdefault(r["category"], Counter())[r["outcome"]] += 1
    total = Counter(r["outcome"] for r in rows)
    false_rows = [r for r in rows if r["outcome"] == FALSE_DIAGNOSIS]
    return {
        "photos": len(rows),
        "false_diagnoses": total[FALSE_DIAGNOSIS],
        "uncertain": total[UNCERTAIN],
        "off_topic": total[OFF_TOPIC],
        "unreadable": total[UNREADABLE],
        "max_false_diagnoses": max_false,
        "meets_ca05": total[FALSE_DIAGNOSIS] <= max_false,
        "per_category": {c: dict(n) for c, n in sorted(per_category.items())},
        "false_diagnosis_photos": [
            {
                "photo": f"{r['category']}/{r['file']}",
                "answer": r["answer"],
                "confidence": r["confidence"],
            }
            for r in false_rows
        ],
    }


def summary_markdown(summary: dict) -> str:
    """Tables to copy into docs/trials/diagnosis-off-topic.md."""
    lines = [
        "| Category | Photos | False diagnoses | Uncertain | Off-topic | Unreadable |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for category, n in summary["per_category"].items():
        lines.append(
            f"| {category} | {sum(n.values())} | {n.get(FALSE_DIAGNOSIS, 0)} | "
            f"{n.get(UNCERTAIN, 0)} | {n.get(OFF_TOPIC, 0)} | {n.get(UNREADABLE, 0)} |"
        )
    lines += [
        (
            f"| **Total** | **{summary['photos']}** | "
            f"**{summary['false_diagnoses']}** | **{summary['uncertain']}** | "
            f"**{summary['off_topic']}** | **{summary['unreadable']}** |"
        ),
        "",
        (
            f"CA-05: at most {summary['max_false_diagnoses']} false diagnoses. "
            f"Met: {'yes' if summary['meets_ca05'] else 'no'}."
        ),
        "",
    ]
    if summary["false_diagnosis_photos"]:
        lines += [
            "| Photo given a disease name | Answer | Confidence |",
            "| --- | --- | ---: |",
        ]
        lines += [
            f"| `{p['photo']}` | {p['answer']} | {p['confidence']} |"
            for p in summary["false_diagnosis_photos"]
        ]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> dict:
    from agritech.diagnosis.classifier import DEFAULT_MODEL, TorchClassifier

    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument(
        "--images", required=True, type=Path, help="one sub-folder per category"
    )
    ap.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    ap.add_argument("--out-dir", type=Path, default=Path("runs/off-topic"))
    args = ap.parse_args(argv)

    images = list_images(args.images)
    if not images:
        logger.error("No image found in %s", args.images)
        raise SystemExit(1)
    if any(category == "" for category, _ in images):
        logger.error("Put every image in a category sub-folder (soil, hand...)")
        raise SystemExit(1)
    if len(images) != EXPECTED_PHOTOS:
        logger.warning("%d photos found, %d expected", len(images), EXPECTED_PHOTOS)

    classifier = TorchClassifier(args.model)
    if classifier.threshold is None:
        # Without the F1 threshold the model never abstains: the count would be wrong.
        logger.error(
            "No calibration.json next to %s: run calibration first", args.model
        )
        raise SystemExit(1)

    rows = []
    for category, path in images:
        photo = path.read_bytes()
        rows.append(
            {
                "category": category,
                "file": path.name,
                "sha256": hashlib.sha256(photo).hexdigest(),
                **measure_one(classifier, photo),
            }
        )

    summary = summarise(rows)
    summary.update(
        date=date.today().isoformat(),
        model=classifier.name,
        threshold=classifier.threshold,
        photo_set_sha256=fingerprint(rows),
    )

    args.out_dir.mkdir(parents=True, exist_ok=True)
    with (args.out_dir / "results.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (args.out_dir / "summary.json").write_text(
        json.dumps(summary, indent=1), encoding="utf-8"
    )
    (args.out_dir / "summary.md").write_text(
        summary_markdown(summary), encoding="utf-8"
    )

    for category, counts in summary["per_category"].items():
        logger.info("%-12s %s", category, dict(counts))
    logger.info(
        "False diagnoses: %d / %d (CA-05: at most %d) -> %s",
        summary["false_diagnoses"],
        summary["photos"],
        MAX_FALSE_DIAGNOSES,
        "met" if summary["meets_ca05"] else "NOT met",
    )
    for p in summary["false_diagnosis_photos"]:
        logger.info("  %s -> %s (%s)", p["photo"], p["answer"], p["confidence"])
    logger.info("Photo set sha256: %s", summary["photo_set_sha256"])
    logger.info("Written to %s/", args.out_dir)
    return summary


if __name__ == "__main__":
    from agritech.core.logging_config import configure_logging

    configure_logging()
    main()
