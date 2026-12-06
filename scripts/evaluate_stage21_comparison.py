"""Stage 21 — сравнение Stage 14 / Stage 17 / Stage 21 на ОДНОМ независимом тесте.

Все три модели оцениваются на stage21_test.csv (90, независимый).
Метрики: accuracy, macro F1, per-class P/R/F1, confusion, распределение, ошибки.
"""

import os

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

import csv
import json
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
REP = ROOT / "data/reports"
LABELS = ["negative", "neutral", "positive"]
LABEL2ID = {"negative": 0, "neutral": 1, "positive": 2}
BASE = "cointegrated/rubert-tiny2"

MODELS = {
    "stage14": ROOT / "models/rubert-news-sentiment-stage14",
    "stage17": ROOT / "models/rubert-news-sentiment-stage17",
    "stage21": ROOT / "models/rubert-news-sentiment-stage21",
}


def load_csv(p):
    return list(csv.DictReader(open(p, encoding="utf-8")))


def evaluate(model_dir, rows, tok):
    model = AutoModelForSequenceClassification.from_pretrained(str(model_dir))
    model.eval()
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model.to(device)
    y_true, y_pred, titles = [], [], []
    for r in rows:
        enc = tok(r["title"], truncation=True, padding="max_length", max_length=256, return_tensors="pt")
        enc = {k: v.to(device) for k, v in enc.items()}
        with torch.no_grad():
            logits = model(**enc).logits
        y_true.append(LABEL2ID[r["manual_label"].strip().lower()])
        y_pred.append(int(logits.argmax(-1).item()))
        titles.append(r["title"])
    return y_true, y_pred, titles


def main():
    rows = load_csv(PROC / "stage21_test.csv")
    tok = AutoTokenizer.from_pretrained(BASE)
    out = {"n_test": len(rows), "models": {}}
    errors = {}
    for name, d in MODELS.items():
        if not d.exists():
            print("нет модели:", name)
            continue
        yt, yp, titles = evaluate(d, rows, tok)
        p, rec, f1, sup = precision_recall_fscore_support(yt, yp, labels=[0, 1, 2], zero_division=0)
        m = {
            "accuracy": float(accuracy_score(yt, yp)),
            "macro_f1": float(f1_score(yt, yp, average="macro")),
            "per_class": {LABELS[i]: {"precision": float(p[i]), "recall": float(rec[i]),
                                      "f1": float(f1[i]), "support": int(sup[i])} for i in range(3)},
            "confusion_matrix": confusion_matrix(yt, yp, labels=[0, 1, 2]).tolist(),
            "prediction_distribution": {LABELS[i]: int(sum(1 for v in yp if v == i)) for i in range(3)},
            "true_distribution": {LABELS[i]: int(sum(1 for v in yt if v == i)) for i in range(3)},
            "predicted_classes": sorted(set(LABELS[i] for i in yp)),
        }
        out["models"][name] = m
        # ошибки (только для stage21)
        if name == "stage21":
            errs = []
            for t, a, b in zip(titles, yt, yp):
                if a != b:
                    errs.append({"title": t, "true": LABELS[a], "pred": LABELS[b]})
            errors[name] = errs
        print(f"{name}: acc={m['accuracy']:.3f} macroF1={m['macro_f1']:.3f} "
              f"posF1={m['per_class']['positive']['f1']:.3f} pred_dist={m['prediction_distribution']}")

    out["errors_stage21"] = errors.get("stage21", [])
    (REP / "stage21_comparison_on_independent_test.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\nСохранено: stage21_comparison_on_independent_test.json")


if __name__ == "__main__":
    main()