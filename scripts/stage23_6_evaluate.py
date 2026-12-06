"""Stage 23.6 — independent test evaluation (diagnostic).

Оценивает A/B/C на 90 валидных записях independent test Stage 21.
Два target:
  - human (stage20_independent_test.csv manual_label) — PRIMARY, human, но до-v4;
  - ai_v4 (stage23_test_v4_ai_labeled.csv v4_manual_label) — SECONDARY, AI, НЕ gold.
Не обучает, не меняет checkpoint/test/v1–v5. Не подбирает пороги.
"""

import os

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

import csv
import json
from collections import Counter
from pathlib import Path

import torch
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_recall_fscore_support,
)
from transformers import AutoModelForSequenceClassification, AutoTokenizer

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data/processed"
MODELS = ROOT / "models/stage23_5"
BASE = "cointegrated/rubert-tiny2"
MAXLEN = 256
LABELS = ["negative", "neutral", "positive"]
LABEL2ID = {"negative": 0, "neutral": 1, "positive": 2}
EXPS = ["a", "b", "c"]


def load_csv(p):
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def metrics(y_true, y_pred):
    p, rec, f1, sup = precision_recall_fscore_support(y_true, y_pred, labels=[0, 1, 2], zero_division=0)
    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "macro_f1": round(float(f1_score(y_true, y_pred, average="macro")), 4),
        "per_class": {LABELS[i]: {"precision": round(float(p[i]), 4), "recall": round(float(rec[i]), 4),
                                   "f1": round(float(f1[i]), 4), "support": int(sup[i])} for i in range(3)},
        "confusion_matrix": confusion_matrix(y_true, y_pred, labels=[0, 1, 2]).tolist(),
        "pred_dist": {LABELS[i]: int(sum(1 for v in y_pred if v == i)) for i in range(3)},
    }


def main():
    test = load_csv(PROC / "stage20_independent_test.csv")
    tv = [r for r in test if r["title"].strip() and r["text"].strip() and r["manual_label"].strip()]
    assert len(tv) == 90, len(tv)
    ai = {r["article_id"]: r for r in load_csv(PROC / "stage23_test_v4_ai_labeled.csv")}

    tok = AutoTokenizer.from_pretrained(BASE)
    enc = tok([r["title"] for r in tv], truncation=True, padding="max_length", max_length=MAXLEN, return_tensors="pt")

    preds = {e: [] for e in EXPS}
    for e in EXPS:
        model = AutoModelForSequenceClassification.from_pretrained(str(MODELS / f"experiment_{e}"))
        model.eval()
        with torch.no_grad():
            logits = model(**{k: v for k, v in enc.items()}).logits
        preds[e] = logits.argmax(-1).tolist()

    # predictions csv
    out_pred = PROC / "stage23_6_test_predictions.csv"
    with open(out_pred, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["article_id", "title", "true_human_label", "true_ai_v4_label",
                                           "pred_a", "pred_b", "pred_c"])
        w.writeheader()
        for i, r in enumerate(tv):
            w.writerow({
                "article_id": r["article_id"], "title": r["title"],
                "true_human_label": r["manual_label"],
                "true_ai_v4_label": ai[r["article_id"]]["v4_manual_label"],
                "pred_a": LABELS[preds["a"][i]], "pred_b": LABELS[preds["b"][i]], "pred_c": LABELS[preds["c"][i]],
            })

    y_human = [LABEL2ID[r["manual_label"]] for r in tv]
    y_ai = [LABEL2ID[ai[r["article_id"]]["v4_manual_label"]] for r in tv]

    results = {"n_test": 90, "targets": {}, "models": {}}
    results["targets"] = {
        "human_stage21": {"dist": dict(Counter(LABELS[i] for i in y_human)), "note": "human, pre-v4"},
        "ai_v4_diagnostic": {"dist": dict(Counter(LABELS[i] for i in y_ai)), "note": "AI, NOT gold"},
    }

    errors = {}
    for e in EXPS:
        yp = preds[e]
        m_h = metrics(y_human, yp)
        m_a = metrics(y_ai, yp)
        results["models"][e] = {"human_target": m_h, "ai_v4_target": m_a}
        # errors vs human target
        errs = []
        for i, r in enumerate(tv):
            if yp[i] != y_human[i]:
                errs.append({"article_id": r["article_id"], "title": r["title"],
                             "true": LABELS[y_human[i]], "pred": LABELS[yp[i]]})
        errors[e] = errs
        results["models"][e]["n_errors_vs_human"] = len(errs)

    out_metrics = ROOT / "data/reports/stage23_6_metrics.json"
    out_metrics.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")

    # summary
    print("=== TEST (90) — vs HUMAN target (pre-v4) ===")
    print(f"{'exp':4} {'acc':>6} {'macroF1':>8} {'negF1':>6} {'neuF1':>6} {'posF1':>6} {'pred(n/u/p)':>14}")
    for e in EXPS:
        m = results["models"][e]["human_target"]; pc = m["per_class"]; pd = m["pred_dist"]
        print(f"{e:4} {m['accuracy']:>6} {m['macro_f1']:>8} {pc['negative']['f1']:>6} {pc['neutral']['f1']:>6} "
              f"{pc['positive']['f1']:>6} {str(pd['negative'])+'/'+str(pd['neutral'])+'/'+str(pd['positive']):>14}")
    print("\n=== TEST (90) — vs AI-v4 target (NOT gold) ===")
    print(f"{'exp':4} {'acc':>6} {'macroF1':>8} {'negF1':>6} {'neuF1':>6} {'posF1':>6}")
    for e in EXPS:
        m = results["models"][e]["ai_v4_target"]; pc = m["per_class"]
        print(f"{e:4} {m['accuracy']:>6} {m['macro_f1']:>8} {pc['negative']['f1']:>6} {pc['neutral']['f1']:>6} {pc['positive']['f1']:>6}")

    print("\nmetrics:", out_metrics)
    print("preds:", out_pred)
    print("errors vs human:", {e: len(v) for e, v in errors.items()})


if __name__ == "__main__":
    main()