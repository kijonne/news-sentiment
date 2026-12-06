"""Stage 20.4 — расчёт согласованности (после заполнения 2-м аннотатором).

Метрики: % совпадений, confusion matrix, Krippendorff's alpha (nominal,
coincidence-matrix, как в Stage 17), согласованность по классам, список разногласий.
Метки НЕ объединяются автоматически — только расчёт.
"""

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data/processed"
REP = ROOT / "data/reports"
CLASSES = ["positive", "negative", "neutral"]


def load(p):
    return list(csv.DictReader(open(p, encoding="utf-8")))


def first_labels():
    m = {}
    for r in load(PROC / "moodnews_manual_dataset_v3.csv"):
        if r["manual_label"] in CLASSES:
            m[r["article_id"]] = r["manual_label"]
    for r in load(PROC / "stage20_independent_test.csv"):
        if r["manual_label"] in CLASSES and r["article_id"] not in m:
            m[r["article_id"]] = r["manual_label"]
    return m


def krippendorff_alpha(pairs):
    """pairs: list of (c1, c2). Nominal, 2 raters, complete.
    alpha = (p_o - p_e)/(1 - p_e), p_o = observed agreement,
    p_e = sum_c p_c^2 (marginal proportions over all ratings)."""
    N = len(pairs)
    T = 2 * N
    n_c = Counter()
    for a, b in pairs:
        n_c[a] += 1
        n_c[b] += 1
    p_o = sum(1 for a, b in pairs if a == b) / N
    p_e = sum((v / T) ** 2 for v in n_c.values())
    if p_e >= 1.0:
        return 1.0 if p_o >= 1.0 else 0.0
    return (p_o - p_e) / (1 - p_e)


def main():
    blind = load(PROC / "stage20_blind_second_annotator.csv")
    fl = first_labels()

    pairs = []
    missing = []
    rows = []
    for r in blind:
        aid = r["article_id"]
        second = r["second_manual_label"].strip()
        first = fl.get(aid, "")
        if not first or second not in CLASSES:
            missing.append((aid, first, second))
            continue
        pairs.append((first, second))
        rows.append({"article_id": aid, "title": r["title"], "first": first, "second": second})

    if not pairs:
        print("Нет заполненных пар (second_manual_label пуст). Заполните файл 2-м аннотатором.")
        return

    N = len(pairs)
    matches = sum(1 for a, b in pairs if a == b)
    agree = matches / N
    alpha = krippendorff_alpha(pairs)

    # confusion matrix first x second
    cm = {a: Counter() for a in CLASSES}
    for a, b in pairs:
        cm[a][b] += 1

    # per-class agreement (recall of each first-label class)
    per_class = {}
    for c in CLASSES:
        tot = sum(cm[c].values())
        per_class[c] = (cm[c][c] / tot) if tot else None

    disagreements = [r for r in rows if r["first"] != r["second"]]

    out = {
        "n_pairs": N,
        "matches": matches,
        "agreement_pct": round(agree * 100, 2),
        "krippendorff_alpha": round(alpha, 4),
        "confusion_matrix": {a: dict(cm[a]) for a in CLASSES},
        "per_class_agreement": per_class,
        "n_disagreements": len(disagreements),
        "disagreements": disagreements,
        "missing_or_invalid": missing,
    }
    (REP / "stage20_4_blind_agreement_metrics.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Пар: {N} | совпадений: {matches} ({agree*100:.1f}%) | alpha: {alpha:.4f}")
    print("Confusion (first -> second):")
    for a in CLASSES:
        print(f"  {a}: {dict(cm[a])}")
    print("Согласованность по классам:", {k: (f"{v*100:.1f}%" if v is not None else "n/a") for k, v in per_class.items()})
    print("Разногласий:", len(disagreements))
    if missing:
        print("Незаполненных/некорректных:", missing)


if __name__ == "__main__":
    main()