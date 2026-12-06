"""Stage 17 (Phase 7) — оценка модели на произвольном тесте + сравнение с Stage 14.

Использование:
  .venv/bin/python scripts/evaluate_stage17.py \
      --model-dir models/rubert-news-sentiment-stage17 \
      --test data/processed/stage14_test.csv \
      --out data/reports/stage17_eval_stage14test.json \
      --preds data/reports/stage17_preds_on_stage14test.csv

--test читает поле label (stage14_*) или manual_label (stage17_*).
"""

import os

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

import argparse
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
LABELS = ["negative", "neutral", "positive"]
LABEL2ID = {"negative": 0, "neutral": 1, "positive": 2}


def get_label(r):
    return (r.get("manual_label") or r.get("label") or "").strip().lower()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-dir", required=True)
    ap.add_argument("--test", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--preds", required=True)
    args = ap.parse_args()

    model_dir = Path(args.model_dir)
    if not model_dir.is_absolute():
        model_dir = ROOT / model_dir
    test_path = Path(args.test)
    if not test_path.is_absolute():
        test_path = ROOT / test_path

    with open(test_path, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    tok = AutoTokenizer.from_pretrained(str(model_dir))
    model = AutoModelForSequenceClassification.from_pretrained(str(model_dir))
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model.to(device)
    model.eval()

    y_true, y_pred = [], []
    for i in range(0, len(rows), 16):
        batch = rows[i:i + 16]
        enc = tok([r["title"] for r in batch], truncation=True, padding="max_length",
                  max_length=256, return_tensors="pt").to(device)
        with torch.no_grad():
            logits = model(**enc).logits
        y_pred.extend(logits.argmax(-1).cpu().tolist())
        y_true.extend(LABEL2ID[get_label(r)] for r in batch)

    p, rec, f1, sup = precision_recall_fscore_support(y_true, y_pred, labels=[0, 1, 2], zero_division=0)
    metrics = {
        "n_test": len(rows),
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "macro_f1": float(f1_score(y_true, y_pred, average="macro")),
        "per_class": {
            LABELS[i]: {"precision": float(p[i]), "recall": float(rec[i]),
                        "f1": float(f1[i]), "support": int(sup[i])}
            for i in range(3)
        },
        "confusion_matrix": confusion_matrix(y_true, y_pred, labels=[0, 1, 2]).tolist(),
        "confusion_matrix_labels": LABELS,
        "prediction_distribution": {LABELS[i]: int(sum(1 for v in y_pred if v == i)) for i in range(3)},
        "true_distribution": {LABELS[i]: int(sum(1 for v in y_true if v == i)) for i in range(3)},
        "predicted_classes": sorted(set(LABELS[i] for i in y_pred)),
    }

    out = Path(args.out)
    if not out.is_absolute():
        out = ROOT / out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")

    preds = Path(args.preds)
    if not preds.is_absolute():
        preds = ROOT / preds
    with open(preds, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["article_id", "title", "true_label", "pred_label"])
        for r, yt, yp in zip(rows, y_true, y_pred):
            w.writerow([r["article_id"], r["title"], LABELS[yt], LABELS[yp]])

    print(json.dumps(metrics, ensure_ascii=False, indent=2))
    print(f"\nМетрики: {out}\nПрогнозы: {preds}")


if __name__ == "__main__":
    main()