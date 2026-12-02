"""Calibrate the model's confidence and set the "uncertain" threshold (EF-16).

Rule frozen at J1 (EF-16): the threshold is set so that the diagnoses the model
gives (confidence at or above the threshold) are right at least 90 % of the
time on the validation split. Below the threshold, `diagnosis.decide` answers
"uncertain".

Method:
1. val.csv is cut in two halves, per class, keeping each near-duplicate group
   whole: a "fit" half and a "check" half.
2. Fit half: one temperature T is chosen so that the confidences match the
   observed accuracy (lowest log loss). Then the threshold is the lowest
   confidence for which the diagnoses at or above it are right >= 90 %.
3. Check half, never used to choose T or the threshold: accuracy of the given
   diagnoses, share of "uncertain" answers, reliability before and after.

Dividing all the scores by T keeps their order, so the predicted class and the
accuracy do not change: only the confidences move. Only val.csv is read; the
locked test split is never opened (ENF-12).

Example, from the repository root:
    uv run python -m agritech.diagnosis.calibration --data data_ccmt \\
        --model src/agritech/diagnosis/weights/best.pt --out-dir runs/calibration

Writes calibration.json next to the model (read by classifier.py) and, in
--out-dir, the reliability table (CSV), the reliability curve (SVG) and a
Markdown summary for docs/trials/diagnosis-calibration.md.

The calculations use plain Python, so that they are tested without PyTorch.
"""

import argparse
import csv
import json
import logging
import math
import random
from collections import defaultdict
from collections.abc import Sequence
from datetime import date
from pathlib import Path

logger = logging.getLogger(__name__)

TARGET_ACCURACY = 0.90  # EF-16, frozen at J1
N_BINS = 10

# One photo: confidence of the predicted class, and whether that class is right.
Pair = tuple[float, bool]


def softmax(scores: Sequence[float], temperature: float = 1.0) -> list[float]:
    """Probabilities from raw scores divided by the temperature."""
    scaled = [s / temperature for s in scores]
    top = max(scaled)
    exps = [math.exp(s - top) for s in scaled]
    total = sum(exps)
    return [e / total for e in exps]


def log_loss(
    logits: Sequence[Sequence[float]], labels: Sequence[int], temperature: float
) -> float:
    """Mean of -log(probability of the right class): lower is better."""
    total = 0.0
    for scores, label in zip(logits, labels, strict=True):
        scaled = [s / temperature for s in scores]
        top = max(scaled)
        log_sum = top + math.log(sum(math.exp(s - top) for s in scaled))
        total += log_sum - scaled[label]
    return total / len(labels)


def fit_temperature(
    logits: Sequence[Sequence[float]],
    labels: Sequence[int],
    low: float = 0.05,
    high: float = 20.0,
    steps: int = 60,
) -> float:
    """Temperature with the lowest log loss (golden-section search on log T).

    The log loss has a single minimum in T, so the search cannot be trapped.
    """
    a, b = math.log(low), math.log(high)
    ratio = (math.sqrt(5) - 1) / 2
    c, d = b - ratio * (b - a), a + ratio * (b - a)
    fc = log_loss(logits, labels, math.exp(c))
    fd = log_loss(logits, labels, math.exp(d))
    for _ in range(steps):
        if fc < fd:
            b, d, fd = d, c, fc
            c = b - ratio * (b - a)
            fc = log_loss(logits, labels, math.exp(c))
        else:
            a, c, fc = c, d, fd
            d = a + ratio * (b - a)
            fd = log_loss(logits, labels, math.exp(d))
    return math.exp((a + b) / 2)


def confidence_and_correct(
    logits: Sequence[Sequence[float]], labels: Sequence[int], temperature: float
) -> list[Pair]:
    """For each photo: confidence of the predicted class, and whether it is right."""
    pairs = []
    for scores, label in zip(logits, labels, strict=True):
        probs = softmax(scores, temperature)
        best = max(range(len(probs)), key=probs.__getitem__)
        pairs.append((probs[best], best == label))
    return pairs


def reliability(
    pairs: Sequence[Pair], n_bins: int = N_BINS
) -> tuple[list[dict], float]:
    """Reliability table (one row per confidence band) and calibration error.

    An honest model has, in each band, an accuracy equal to its mean confidence.
    The expected calibration error (ECE) is the average gap, weighted by photos.
    """
    bands: list[list[Pair]] = [[] for _ in range(n_bins)]
    for conf, ok in pairs:
        bands[min(int(conf * n_bins), n_bins - 1)].append((conf, ok))
    rows, ece = [], 0.0
    for i, content in enumerate(bands):
        row = {
            "low": round(i / n_bins, 2),
            "high": round((i + 1) / n_bins, 2),
            "photos": len(content),
            "mean_confidence": None,
            "accuracy": None,
        }
        if content:
            mean_conf = sum(c for c, _ in content) / len(content)
            accuracy = sum(ok for _, ok in content) / len(content)
            row["mean_confidence"] = round(mean_conf, 4)
            row["accuracy"] = round(accuracy, 4)
            ece += len(content) / len(pairs) * abs(accuracy - mean_conf)
        rows.append(row)
    return rows, round(ece, 4)


def choose_threshold(
    pairs: Sequence[Pair], target: float = TARGET_ACCURACY
) -> float | None:
    """Lowest confidence t such that the photos at or above t are right >= target.

    The lowest such t keeps the most diagnoses. None if no t reaches the target.
    """
    ordered = sorted(pairs, key=lambda p: p[0], reverse=True)
    right, best = 0, None
    for k, (conf, ok) in enumerate(ordered, start=1):
        right += ok
        # Equal confidences are kept together, so the set is exactly {>= conf}.
        if k < len(ordered) and ordered[k][0] == conf:
            continue
        if right / k >= target:
            best = conf
    return best


def coverage(pairs: Sequence[Pair], threshold: float | None) -> dict:
    """What the threshold does, with the same rule as `diagnosis.decide`."""
    given = [ok for conf, ok in pairs if threshold is None or conf >= threshold]
    n = len(pairs)
    return {
        "photos": n,
        "diagnoses_given": len(given),
        "share_uncertain": round(1 - len(given) / n, 4) if n else 0.0,
        "accuracy_given": round(sum(given) / len(given), 4) if given else None,
        "accuracy_all": round(sum(ok for _, ok in pairs) / n, 4) if n else None,
    }


def split_halves(rows: Sequence[dict], seed: int = 42) -> tuple[list[int], list[int]]:
    """Row numbers of the fit half and of the check half.

    Each near-duplicate group (column 'cluster') stays in one half, so that the
    check half does not contain near-copies of the photos used to fit. Groups
    are dealt out class by class, so both halves have every class.
    """
    groups: dict[str, list[int]] = defaultdict(list)
    for i, row in enumerate(rows):
        groups[str(row.get("cluster") or row["path"])].append(i)
    by_label: dict[str, list[str]] = defaultdict(list)
    for key in sorted(groups):
        by_label[rows[groups[key][0]]["label"]].append(key)
    rng = random.Random(seed)
    fit: list[int] = []
    check: list[int] = []
    for label in sorted(by_label):
        keys = by_label[label]
        rng.shuffle(keys)
        for j, key in enumerate(keys):
            (fit if j % 2 == 0 else check).extend(groups[key])
    return sorted(fit), sorted(check)


def reliability_svg(before: list[dict], after: list[dict]) -> str:
    """Reliability curve: accuracy against confidence, before and after calibration."""
    size, pad = 360, 50

    def point(conf: float, acc: float) -> str:
        return f"{pad + conf * size:.1f},{pad + (1 - acc) * size:.1f}"

    out = [
        (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{size + 2 * pad}" '
            f'height="{size + 2 * pad + 20}" font-family="sans-serif" font-size="12">'
        ),
        '<rect width="100%" height="100%" fill="white"/>',
        (
            f'<rect x="{pad}" y="{pad}" width="{size}" height="{size}" '
            'fill="none" stroke="#999"/>'
        ),
        (
            f'<line x1="{pad}" y1="{pad + size}" x2="{pad + size}" y2="{pad}" '
            'stroke="#999" stroke-dasharray="4 4"/>'
        ),
        (
            f'<text x="{pad}" y="{pad - 20}" font-size="14">'
            "Reliability on the check half (dashed line: honest model)</text>"
        ),
    ]
    for k in range(0, 11, 2):
        v = k / 10
        out.append(
            f'<text x="{pad + v * size:.0f}" y="{pad + size + 16}" '
            f'text-anchor="middle">{v:.1f}</text>'
        )
        out.append(
            f'<text x="{pad - 6}" y="{pad + (1 - v) * size + 4:.0f}" '
            f'text-anchor="end">{v:.1f}</text>'
        )
    out.append(
        f'<text x="{pad + size / 2}" y="{pad + size + 34}" text-anchor="middle">'
        "Confidence given by the model</text>"
    )
    out.append(
        f'<text x="14" y="{pad + size / 2}" text-anchor="middle" '
        f'transform="rotate(-90 14 {pad + size / 2})">Share of right answers</text>'
    )
    for rows, colour, name, y in (
        (before, "#c0392b", "before", pad + size - 30),
        (after, "#2471a3", "after", pad + size - 12),
    ):
        pts = [point(r["mean_confidence"], r["accuracy"]) for r in rows if r["photos"]]
        out.append(
            f'<polyline points="{" ".join(pts)}" fill="none" stroke="{colour}" '
            'stroke-width="2"/>'
        )
        out.extend(
            f'<circle cx="{p.split(",")[0]}" cy="{p.split(",")[1]}" r="3" '
            f'fill="{colour}"/>'
            for p in pts
        )
        out.append(
            f'<line x1="{pad + size - 140}" y1="{y - 4}" '
            f'x2="{pad + size - 120}" y2="{y - 4}" '
            f'stroke="{colour}" stroke-width="2"/>'
        )
        out.append(f'<text x="{pad + size - 114}" y="{y}">{name} calibration</text>')
    out.append("</svg>")
    return "\n".join(out)


def summary_markdown(result: dict, before: list[dict], after: list[dict]) -> str:
    """Tables to copy into docs/trials/diagnosis-calibration.md."""
    check, fit = result["check_half"], result["fit_half"]

    def pct(x: float | None) -> str:
        return "—" if x is None else f"{100 * x:.1f} %"

    lines = [
        "| Setting | Value |",
        "| --- | --- |",
        f"| Temperature T | {result['temperature']:.4f} |",
        f'| Threshold ("uncertain" below) | {result["threshold"]:.4f} |',
        f"| Rule (EF-16) | given diagnoses right >= {pct(result['target_accuracy'])} |",
        (
            f"| Validation photos, fit half / check half | {fit['photos']} / "
            f"{check['photos']} |"
        ),
        f"| Model (sha256) | `{result['model_sha256'][:16]}…` |",
        f"| val.csv (sha256) | `{result['val_csv_sha256'][:16]}…` |",
        "",
        "| Check half | Value |",
        "| --- | --- |",
        f"| Accuracy, all photos (unchanged by T) | {pct(check['accuracy_all'])} |",
        f"| Right among the diagnoses given | {pct(check['accuracy_given'])} |",
        f'| Share of "uncertain" answers | {pct(check["share_uncertain"])} |',
        (
            f"| Calibration error (ECE), before / after | {check['ece_before']:.3f} / "
            f"{check['ece_after']:.3f} |"
        ),
        f"| Rule met on the check half | {'yes' if check['meets_target'] else 'no'} |",
        "",
        (
            "| Confidence band | Before: photos | Before: confidence / right | "
            "After: photos | After: confidence / right |"
        ),
        "| --- | ---: | --- | ---: | --- |",
    ]
    for b, a in zip(before, after, strict=True):
        lines.append(
            f"| {b['low']:.1f} to {b['high']:.1f} | {b['photos']} | "
            f"{pct(b['mean_confidence'])} / {pct(b['accuracy'])} | {a['photos']} | "
            f"{pct(a['mean_confidence'])} / {pct(a['accuracy'])} |"
        )
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> dict:
    from agritech.diagnosis.classifier import DEFAULT_MODEL

    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument(
        "--data", required=True, type=Path, help="folder written by prepare_data"
    )
    ap.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    ap.add_argument("--root", type=Path, help="override the photo folder")
    ap.add_argument("--out-dir", type=Path, default=Path("runs/calibration"))
    ap.add_argument("--target", type=float, default=TARGET_ACCURACY)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--batch", type=int, default=64)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--device", default="auto")
    args = ap.parse_args(argv)

    # PyTorch only here, so that the functions above are tested without it.
    from torch.utils.data import DataLoader

    from agritech.data.common import load_meta, read_manifest, sha256_file
    from agritech.diagnosis.model import (
        ManifestDataset,
        eval_transform,
        load_checkpoint,
        pick_device,
        predict_logits,
    )

    device = pick_device(args.device)
    _, root, _ = load_meta(args.data, args.root)
    model, ck = load_checkpoint(args.model, device)
    rows = read_manifest(args.data / "val.csv")
    dataset = ManifestDataset(rows, root, ck["classes"], eval_transform(ck["img_size"]))
    loader = DataLoader(
        dataset, batch_size=args.batch, shuffle=False, num_workers=args.workers
    )
    logger.info("Scoring %d validation photos…", len(rows))
    logits_t, labels_t = predict_logits(model, loader, device)
    logits, labels = logits_t.tolist(), labels_t.tolist()

    fit_idx, check_idx = split_halves(rows, args.seed)
    fit_logits = [logits[i] for i in fit_idx]
    fit_labels = [labels[i] for i in fit_idx]
    check_logits = [logits[i] for i in check_idx]
    check_labels = [labels[i] for i in check_idx]

    temperature = fit_temperature(fit_logits, fit_labels)
    fit_pairs = confidence_and_correct(fit_logits, fit_labels, temperature)
    threshold = choose_threshold(fit_pairs, args.target)
    if threshold is None:
        logger.error("No threshold reaches %.0f %% on the fit half", 100 * args.target)
        raise SystemExit(1)

    before = confidence_and_correct(check_logits, check_labels, 1.0)
    after = confidence_and_correct(check_logits, check_labels, temperature)
    rel_before, ece_before = reliability(before)
    rel_after, ece_after = reliability(after)
    check = coverage(after, threshold)
    check.update(
        ece_before=ece_before,
        ece_after=ece_after,
        meets_target=check["accuracy_given"] is not None
        and check["accuracy_given"] >= args.target,
    )

    result = {
        "temperature": temperature,
        "threshold": threshold,
        "rule": "EF-16: given diagnoses right >= target on the validation split",
        "target_accuracy": args.target,
        "date": date.today().isoformat(),
        "model_sha256": sha256_file(args.model),
        "val_csv_sha256": sha256_file(args.data / "val.csv"),
        "split": {
            "method": "val.csv in two halves, per class, near-duplicate groups whole",
            "seed": args.seed,
        },
        "fit_half": coverage(fit_pairs, threshold),
        "check_half": check,
    }

    calibration_path = args.model.parent / "calibration.json"
    calibration_path.write_text(json.dumps(result, indent=1), encoding="utf-8")
    args.out_dir.mkdir(parents=True, exist_ok=True)
    with (args.out_dir / "reliability.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        writer = csv.DictWriter(
            f, ["calibration", "low", "high", "photos", "mean_confidence", "accuracy"]
        )
        writer.writeheader()
        for name, table in (("before", rel_before), ("after", rel_after)):
            writer.writerows({"calibration": name, **r} for r in table)
    (args.out_dir / "reliability.svg").write_text(
        reliability_svg(rel_before, rel_after), encoding="utf-8"
    )
    (args.out_dir / "summary.md").write_text(
        summary_markdown(result, rel_before, rel_after), encoding="utf-8"
    )

    logger.info("Temperature %.4f | threshold %.4f", temperature, threshold)
    logger.info(
        "Check half: %d photos, right among diagnoses given %.1f %%, uncertain %.1f %%",
        check["photos"],
        100 * (check["accuracy_given"] or 0),
        100 * check["share_uncertain"],
    )
    logger.info("ECE before %.3f | after %.3f", ece_before, ece_after)
    logger.info(
        "Rule met on the check half: %s", "yes" if check["meets_target"] else "NO"
    )
    logger.info("Written: %s and %s/", calibration_path, args.out_dir)
    return result


if __name__ == "__main__":
    from agritech.core.logging_config import configure_logging

    configure_logging()
    main()
