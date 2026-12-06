"""Stage 11 — повторная оценка экспериментальной модели на validation-выборке.

Примеры:
  # Оценить экспериментальную модель
  .venv/bin/python scripts/evaluate_stage11.py \
      --model-dir models/experiments/stage11 \
      --val models/experiments/stage11/val_split.csv

  # Сравнить с исходной (baseline) моделью на той же выборке
  .venv/bin/python scripts/evaluate_stage11.py \
      --model-dir models/experiments/stage11 \
      --val models/experiments/stage11/val_split.csv \
      --compare models/rubert-news-sentiment
"""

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

LABELS = ["negative", "neutral", "positive"]
LABEL2ID = {"negative": 0, "neutral": 1, "positive": 2}
ID2LABEL = {v: k for k, v in LABEL2ID.items()}


def load_val(path):
    with open(path, newline="", encoding="utf-8") as f:
        return [r for r in csv.DictReader(f) if (r.get("label") or "").strip().lower() in LABEL2ID]


def evaluate(model_dir, rows, max_length=128, batch_size=16):
    tok = AutoTokenizer.from_pretrained(model_dir)
    model = AutoModelForSequenceClassification.from_pretrained(model_dir)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model.to(device)
    model.eval()

    y_true, y_pred = [], []
    for i in range(0, len(rows), batch_size):
        batch = rows[i : i + batch_size]
        enc = tok(
            [r["title"] for r in batch],
            truncation=True,
            padding="max_length",
            max_length=max_length,
            return_tensors="pt",
        ).to(device)
        with torch.no_grad():
            logits = model(**enc).logits
        preds = logits.argmax(-1).cpu().tolist()
        y_pred.extend(preds)
        y_true.extend(LABEL2ID[r["label"].strip().lower()] for r in batch)

    p, rec, f1, sup = precision_recall_fscore_support(
        y_true, y_pred, labels=[0, 1, 2], zero_division=0
    )
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1, 2]).tolist()
    return {
        "model_dir": str(model_dir),
        "device": device,
        "n": len(rows),
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "macro_f1": float(f1_score(y_true, y_pred, average="macro")),
        "per_class": {
            LABELS[i]: {
                "precision": float(p[i]),
                "recall": float(rec[i]),
                "f1": float(f1[i]),
                "support": int(sup[i]),
            }
            for i in range(3)
        },
        "confusion_matrix": cm,
        "confusion_matrix_labels": LABELS,
        "predicted_classes": sorted(set(LABELS[i] for i in y_pred)),
        "n_positive_predicted": sum(1 for i in y_pred if LABELS[i] == "positive"),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-dir", default="models/experiments/stage11")
    ap.add_argument("--val", default="models/experiments/stage11/val_split.csv")
    ap.add_argument("--compare", default=None, help="Путь к baseline-модели для сравнения")
    ap.add_argument("--out", default=None, help="Куда сохранить JSON-отчёт")
    args = ap.parse_args()

    rows = load_val(args.val)
    print(f"Validation примеров: {len(rows)}")

    result = evaluate(args.model_dir, rows)
    print("\n=== Экспериментальная модель ===")
    print(json.dumps(result, ensure_ascii=False, indent=2))

    if args.compare:
        base = evaluate(args.compare, rows)
        print("\n=== Baseline (исходная модель) на той же выборке ===")
        print(json.dumps(base, ensure_ascii=False, indent=2))
        result = {"experiment": result, "baseline": base, "val": args.val, "n": len(rows)}

    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\nОтчёт сохранён: {args.out}")


if __name__ == "__main__":
    main()