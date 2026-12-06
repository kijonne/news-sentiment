"""Stage 23.1.3 — диагностическая переоценка Stage 14/17/21 на AI-v4 test (90).

Вход: data/processed/stage23_test_v4_ai_labeled.csv (v4_manual_label, AI-разметка).
Выход: data/processed/stage23_1_3_ai_v4_predictions.csv
       data/reports/stage23_1_3_ai_v4_metrics.json
Все модели: вход title, max_length 256, одинаковый preprocessing. Метки — AI (v4_ai_recheck).
"""

import os

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

import csv
import json
from pathlib import Path

import torch
import torch.nn.functional as F
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score,
                             precision_recall_fscore_support)
from transformers import AutoModelForSequenceClassification, AutoTokenizer

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data/processed"
REP = ROOT / "data/reports"
LABELS = ["negative", "neutral", "positive"]
LABEL2ID = {"negative": 0, "neutral": 1, "positive": 2}
MAXLEN = 256

MODELS = {
    "stage14": ROOT / "models/rubert-news-sentiment-stage14",
    "stage17": ROOT / "models/rubert-news-sentiment-stage17",
    "stage21": ROOT / "models/rubert-news-sentiment-stage21",
}


def main():
    rows = list(csv.DictReader(open(PROC / "stage23_test_v4_ai_labeled.csv", encoding="utf-8")))
    assert len(rows) == 90, len(rows)
    device = "cuda" if torch.cuda.is_available() else "cpu"

    preds = {name: [] for name in MODELS}   # list of (pred_label, conf)
    for name, d in MODELS.items():
        assert d.exists(), f"нет checkpoint: {name}"
        tok = AutoTokenizer.from_pretrained(str(d))
        model = AutoModelForSequenceClassification.from_pretrained(str(d)).to(device).eval()
        for r in rows:
            enc = tok(r["title"], truncation=True, padding="max_length", max_length=MAXLEN, return_tensors="pt")
            enc = {k: v.to(device) for k, v in enc.items()}
            with torch.no_grad():
                probs = F.softmax(model(**enc).logits, dim=-1)[0]
            conf, idx = probs.max(-1)
            preds[name].append((LABELS[int(idx)], round(float(conf), 4)))

    # ---- predictions CSV ----
    out_cols = ["article_id", "v4_manual_label"]
    for name in MODELS:
        out_cols += [f"{name}_prediction", f"{name}_confidence"]
    with open(PROC / "stage23_1_3_ai_v4_predictions.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=out_cols)
        w.writeheader()
        for i, r in enumerate(rows):
            row = {"article_id": r["article_id"], "v4_manual_label": r["v4_manual_label"]}
            for name in MODELS:
                row[f"{name}_prediction"], row[f"{name}_confidence"] = preds[name][i]
            w.writerow(row)

    # ---- metrics ----
    yt = [LABEL2ID[r["v4_manual_label"]] for r in rows]
    result = {"n_test": len(rows), "target": "v4_manual_label (v4_ai_recheck)",
              "device": device, "models": {}}
    for name in MODELS:
        yp = [LABEL2ID[p] for p, _ in preds[name]]
        p, rec, f1, sup = precision_recall_fscore_support(yt, yp, labels=[0, 1, 2], zero_division=0)
        result["models"][name] = {
            "accuracy": float(accuracy_score(yt, yp)),
            "macro_f1": float(f1_score(yt, yp, average="macro")),
            "per_class": {LABELS[i]: {"precision": float(p[i]), "recall": float(rec[i]),
                                      "f1": float(f1[i]), "support": int(sup[i])} for i in range(3)},
            "confusion_matrix": confusion_matrix(yt, yp, labels=[0, 1, 2]).tolist(),
            "prediction_distribution": {LABELS[i]: int(sum(1 for v in yp if v == i)) for i in range(3)},
        }
    result["true_distribution"] = {LABELS[i]: int(sum(1 for v in yt if v == i)) for i in range(3)}
    (REP / "stage23_1_3_ai_v4_metrics.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    print("n_test:", len(rows), "| target: v4_manual_label (AI)")
    print("true dist:", result["true_distribution"])
    for name in MODELS:
        m = result["models"][name]
        print(f"{name}: acc={m['accuracy']:.3f} macroF1={m['macro_f1']:.3f} "
              f"posF1={m['per_class']['positive']['f1']:.3f} pred={m['prediction_distribution']}")
    print("saved:", (PROC / 'stage23_1_3_ai_v4_predictions.csv').relative_to(ROOT))
    print("saved:", (REP / 'stage23_1_3_ai_v4_metrics.json').relative_to(ROOT))


if __name__ == "__main__":
    main()