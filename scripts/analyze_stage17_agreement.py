"""Stage 17 (Phase 2) — анализ согласованности 1-го и 2-го аннотаторов.

Объединяет по article_id, считает:
  - % полного совпадения;
  - confusion matrix (строки = 1-й, столбцы = 2-й);
  - Krippendorff's alpha (nominal);
  - precision/recall/F1 2-го относительно 1-го (описательно);
  - согласованность по классам;
  - список расхождений.

Также формирует stage17_disagreements.csv (adjudicated_* пусты — ждём человека).
"""

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data/processed"
REP = ROOT / "data/reports"
CLASSES = ["positive", "negative", "neutral"]
VALID = set(CLASSES)


def load(p):
    with open(ROOT / p, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def krippendorff_alpha_nominal(pairs):
    """pairs: list of (c1, c2). Krippendorff's alpha для номинальных данных, 2 кодера."""
    labels = sorted({x for p in pairs for x in p})
    idx = {l: i for i, l in enumerate(labels)}
    K = len(labels)
    n = len(pairs)
    # coincidence matrix
    O = [[0.0] * K for _ in range(K)]
    for a, b in pairs:
        ia, ib = idx[a], idx[b]
        if ia == ib:
            O[ia][ia] += 2.0  # (2*2-2)/(2-1) = 2
        else:
            O[ia][ib] += 1.0
            O[ib][ia] += 1.0
    T = sum(sum(row) for row in O)
    Do = (T - sum(O[i][i] for i in range(K))) / T
    n_c = [sum(O[i]) for i in range(K)]  # row sums == col sums
    # De — вероятность случайного несогласия (пропорция), с поправкой (T-1)
    De = (sum(n_c) ** 2 - sum(x * x for x in n_c)) / (T * (T - 1))
    alpha = 1.0 - Do / De
    return alpha, Do, De


def prf_second_vs_first(pairs):
    """precision/recall/F1 2-го (pred) относительно 1-го (true), по классам + macro."""
    out = {}
    f1s = []
    for c in CLASSES:
        tp = sum(1 for t, p in pairs if t == c and p == c)
        fp = sum(1 for t, p in pairs if t != c and p == c)
        fn = sum(1 for t, p in pairs if t == c and p != c)
        prec = tp / (tp + fp) if (tp + fp) else 0.0
        rec = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
        out[c] = {"precision": prec, "recall": rec, "f1": f1,
                  "support_first": tp + fn, "support_second": tp + fp}
        f1s.append(f1)
    out["macro_f1"] = sum(f1s) / len(f1s)
    return out


def main():
    blind = load("data/processed/stage17_second_annotator.csv")
    s12 = {r["article_id"]: r for r in load("data/processed/stage12_manual_labeling.csv")}
    s15 = {r["article_id"]: r for r in load("data/processed/stage15_manual_labeling.csv")}
    first = {}
    first.update(s12)
    first.update(s15)

    pairs = []
    rows = []
    for b in blind:
        aid = b["article_id"]
        f = first[aid]
        fl = f["manual_label"].strip()
        sl = b["second_manual_label"].strip()
        assert fl in VALID and sl in VALID, (aid, fl, sl)
        pairs.append((fl, sl))
        rows.append({
            "article_id": aid, "title": b["title"],
            "available_text": b["available_text"], "text_source": b["text_source"],
            "source": f["source"], "topic": f["topic"],
            "first_manual_label": fl, "second_manual_label": sl,
        })

    n = len(pairs)
    agree = sum(1 for a, b in pairs if a == b)
    pct = agree / n

    # confusion matrix (first x second)
    cm = {c: {c2: 0 for c2 in CLASSES} for c in CLASSES}
    for a, b in pairs:
        cm[a][b] += 1

    alpha, Do, De = krippendorff_alpha_nominal(pairs)
    prf = prf_second_vs_first(pairs)

    # per-class agreement (из всех, где 1-й == класс)
    per_class_agree = {}
    for c in CLASSES:
        tot = sum(1 for a, b in pairs if a == c)
        ag = sum(1 for a, b in pairs if a == c and b == c)
        per_class_agree[c] = {"n_first": tot, "agree": ag,
                              "pct": (ag / tot) if tot else None}

    # disagreements
    dis = [r for r in rows if r["first_manual_label"] != r["second_manual_label"]]

    # disagreements CSV (для человека; adjudicated_* пусты)
    dis_cols = ["article_id", "title", "first_manual_label", "second_manual_label",
                "adjudicated_label", "adjudication_comment", "adjudication_status",
                "available_text", "text_source", "source", "topic"]
    with open(PROC / "stage17_disagreements.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=dis_cols)
        w.writeheader()
        for r in dis:
            w.writerow({
                "article_id": r["article_id"], "title": r["title"],
                "first_manual_label": r["first_manual_label"],
                "second_manual_label": r["second_manual_label"],
                "adjudicated_label": "", "adjudication_comment": "",
                "adjudication_status": "pending",
                "available_text": r["available_text"], "text_source": r["text_source"],
                "source": r["source"], "topic": r["topic"],
            })

    # thematic patterns of disagreements
    topic_dis = Counter(r["topic"] for r in dis)
    pair_dis = Counter((r["first_manual_label"], r["second_manual_label"]) for r in dis)

    summary = {
        "n": n, "agree": agree, "agreement_pct": pct,
        "krippendorff_alpha_nominal": alpha,
        "observed_disagreement_Do": Do, "expected_disagreement_De": De,
        "confusion_matrix_first_x_second": cm,
        "second_vs_first_prf": prf,
        "per_class_agreement": per_class_agree,
        "n_disagreements": len(dis),
        "disagreement_pairs": {f"{a}->{b}": v for (a, b), v in pair_dis.items()},
        "disagreements_by_topic": dict(topic_dis),
        "first_dist": dict(Counter(a for a, b in pairs)),
        "second_dist": dict(Counter(b for a, b in pairs)),
    }
    (REP / "stage17_agreement_metrics.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print(json.dumps({k: v for k, v in summary.items()
                      if k not in ("confusion_matrix_first_x_second",)}, ensure_ascii=False, indent=2))
    print("\n=== CONFUSION MATRIX (first x second) ===")
    print("            " + "  ".join(f"{c:>9}" for c in CLASSES))
    for a in CLASSES:
        print(f"{a:>10}  " + "  ".join(f"{cm[a][b]:>9}" for b in CLASSES))
    print(f"\n=== DISAGREEMENTS ({len(dis)}) ===")
    for r in dis:
        print(f"  {r['article_id']} [{r['first_manual_label']} vs {r['second_manual_label']}] "
              f"{r['topic'][:12]:12} | {r['title'][:70]}")


if __name__ == "__main__":
    main()