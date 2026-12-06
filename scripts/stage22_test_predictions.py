"""Stage 22 — полные предсказания Stage 21 на независимом test (с confidence).

Выход: data/processed/stage22_test_predictions.csv
Поля: article_id, title, true_label, pred_label, confidence, source, topic,
      text_source, group_id, available_text.
"""

import os

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

import csv
from pathlib import Path

import torch
import torch.nn.functional as F
from transformers import AutoModelForSequenceClassification, AutoTokenizer

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data/processed"
LABELS = ["negative", "neutral", "positive"]
LABEL2ID = {"negative": 0, "neutral": 1, "positive": 2}
BASE = "cointegrated/rubert-tiny2"
MODEL = ROOT / "models/rubert-news-sentiment-stage21"


def main():
    rows = list(csv.DictReader(open(PROC / "stage21_test.csv", encoding="utf-8")))
    tok = AutoTokenizer.from_pretrained(str(MODEL))
    model = AutoModelForSequenceClassification.from_pretrained(str(MODEL))
    model.eval()
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    model.to(dev)

    out = []
    for r in rows:
        enc = tok(r["title"], truncation=True, padding="max_length", max_length=256, return_tensors="pt")
        enc = {k: v.to(dev) for k, v in enc.items()}
        with torch.no_grad():
            probs = F.softmax(model(**enc).logits, dim=-1)[0]
        conf, idx = probs.max(-1)
        out.append({
            "article_id": r["article_id"], "title": r["title"],
            "true_label": r["manual_label"], "pred_label": LABELS[int(idx)],
            "confidence": round(float(conf), 4),
            "source": r.get("source", ""), "topic": r.get("topic", ""),
            "text_source": r.get("text_source", ""), "group_id": r.get("group_id", ""),
            "available_text": r.get("text", ""),
        })

    cols = ["article_id", "title", "true_label", "pred_label", "confidence",
            "source", "topic", "text_source", "group_id", "available_text"]
    with open(PROC / "stage22_test_predictions.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(out)

    from collections import Counter
    print("rows:", len(out))
    print("correct:", sum(1 for x in out if x["true_label"] == x["pred_label"]))
    print("errors:", sum(1 for x in out if x["true_label"] != x["pred_label"]))
    print("pred dist:", dict(Counter(x["pred_label"] for x in out)))


if __name__ == "__main__":
    main()