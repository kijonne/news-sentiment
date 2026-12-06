"""Stage 17 (Phase 6) — обучение MoodNews Sentiment v2 (rubert-tiny2, 3 класса).

Вход: title. Цель: manual_label (dataset v1). База: cointegrated/rubert-tiny2 (локальный кэш).
Разбиение: stage17_{train,validation,test}.csv. Stage 14 test (45) НЕ используется.
Результат: models/rubert-news-sentiment-stage17/ (изолированно от Stage 14 и production).
"""

import os

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

import argparse
import csv
import json
import random
from pathlib import Path

import numpy as np
import torch
from datasets import Dataset
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_recall_fscore_support,
)
from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
    EarlyStoppingCallback,
    Trainer,
    TrainingArguments,
)

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data/processed"
BASE = "cointegrated/rubert-tiny2"

LABEL2ID = {"negative": 0, "neutral": 1, "positive": 2}
ID2LABEL = {v: k for k, v in LABEL2ID.items()}
LABELS = ["negative", "neutral", "positive"]


def load_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def set_seed(seed):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)


class WeightedTrainer(Trainer):
    def __init__(self, class_weights=None, **kw):
        super().__init__(**kw)
        self.class_weights = class_weights

    def compute_loss(self, model, inputs, return_outputs=False, **kw):
        labels = inputs.get("labels")
        outputs = model(**inputs)
        logits = outputs.get("logits")
        if self.class_weights is not None:
            loss = torch.nn.functional.cross_entropy(
                logits, labels, weight=self.class_weights.to(logits.device)
            )
        else:
            loss = outputs.loss
        return (loss, outputs) if return_outputs else loss


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lr", type=float, default=5e-5)
    ap.add_argument("--epochs", type=int, default=8)
    ap.add_argument("--batch-size", type=int, default=8)
    ap.add_argument("--max-length", type=int, default=256)
    ap.add_argument("--patience", type=int, default=2)
    ap.add_argument("--class-weights", action="store_true", default=True)
    ap.add_argument("--no-class-weights", dest="class_weights", action="store_false")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--output", required=True)
    ap.add_argument("--eval-test", action="store_true", help="Оценить на stage17_test (только финальная оценка)")
    args = ap.parse_args()

    out = Path(args.output)
    if not out.is_absolute():
        out = ROOT / out
    out.mkdir(parents=True, exist_ok=True)
    set_seed(args.seed)

    train_rows = load_csv(PROC / "stage17_train.csv")
    val_rows = load_csv(PROC / "stage17_validation.csv")
    test_rows = load_csv(PROC / "stage17_test.csv")

    tok = AutoTokenizer.from_pretrained(BASE)

    def to_ds(rows):
        ds = Dataset.from_dict(
            {"text": [r["title"] for r in rows],
             "label": [LABEL2ID[r["manual_label"].strip().lower()] for r in rows]}
        )
        return ds.map(
            lambda b: tok(b["text"], truncation=True, padding="max_length", max_length=args.max_length),
            batched=True,
        )

    train_ds = to_ds(train_rows)
    val_ds = to_ds(val_rows)
    test_ds = to_ds(test_rows)

    model = AutoModelForSequenceClassification.from_pretrained(
        BASE, num_labels=3, id2label=ID2LABEL, label2id=LABEL2ID
    )

    class_weights = None
    if args.class_weights:
        from collections import Counter
        cnt = Counter(LABEL2ID[r["manual_label"].strip().lower()] for r in train_rows)
        n = len(train_rows)
        w = [n / (3 * cnt[i]) for i in range(3)]
        class_weights = torch.tensor(w, dtype=torch.float)
        print(f"Class weights: {dict(zip(LABELS, [round(x, 3) for x in w]))}")

    def compute_metrics(p):
        preds = p.predictions.argmax(-1)
        return {
            "accuracy": accuracy_score(p.label_ids, preds),
            "macro_f1": f1_score(p.label_ids, preds, average="macro"),
        }

    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"Устройство: {device}")

    ta = TrainingArguments(
        output_dir=str(out / "checkpoint"),
        num_train_epochs=args.epochs,
        per_device_train_batch_size=args.batch_size,
        per_device_eval_batch_size=args.batch_size,
        learning_rate=args.lr,
        eval_strategy="epoch",
        save_strategy="epoch",
        load_best_model_at_end=True,
        metric_for_best_model="macro_f1",
        greater_is_better=True,
        seed=args.seed,
        data_seed=args.seed,
        logging_strategy="epoch",
        report_to=[],
    )

    trainer = WeightedTrainer(
        model=model,
        args=ta,
        train_dataset=train_ds,
        eval_dataset=val_ds,
        compute_metrics=compute_metrics,
        callbacks=[EarlyStoppingCallback(early_stopping_patience=args.patience)],
        class_weights=class_weights,
    )
    trainer.train()

    vp = trainer.predict(val_ds)
    vy = vp.label_ids
    vp_pred = vp.predictions.argmax(-1)
    val_metrics = {
        "accuracy": float(accuracy_score(vy, vp_pred)),
        "macro_f1": float(f1_score(vy, vp_pred, average="macro")),
        "pred_dist": {LABELS[i]: int(sum(1 for v in vp_pred if v == i)) for i in range(3)},
    }

    result = {
        "config": {
            "lr": args.lr,
            "epochs_requested": args.epochs,
            "epochs_effective": trainer.state.epoch,
            "batch_size": args.batch_size,
            "max_length": args.max_length,
            "class_weights": args.class_weights,
            "patience": args.patience,
            "seed": args.seed,
            "device": device,
            "base_model": BASE,
            "input_field": "title",
            "label_field": "manual_label",
            "n_train": len(train_rows),
            "n_val": len(val_rows),
            "n_test": len(test_rows),
        },
        "val_metrics": val_metrics,
    }

    if args.eval_test:
        tp = trainer.predict(test_ds)
        yt = tp.label_ids
        yp = tp.predictions.argmax(-1)
        p, rec, f1, sup = precision_recall_fscore_support(yt, yp, labels=[0, 1, 2], zero_division=0)
        result["test_metrics"] = {
            "n_test": len(test_rows),
            "accuracy": float(accuracy_score(yt, yp)),
            "macro_f1": float(f1_score(yt, yp, average="macro")),
            "per_class": {
                LABELS[i]: {
                    "precision": float(p[i]), "recall": float(rec[i]),
                    "f1": float(f1[i]), "support": int(sup[i]),
                } for i in range(3)
            },
            "confusion_matrix": confusion_matrix(yt, yp, labels=[0, 1, 2]).tolist(),
            "confusion_matrix_labels": LABELS,
            "prediction_distribution": {LABELS[i]: int(sum(1 for v in yp if v == i)) for i in range(3)},
            "true_distribution": {LABELS[i]: int(sum(1 for v in yt if v == i)) for i in range(3)},
            "predicted_classes": sorted(set(LABELS[i] for i in yp)),
        }

    model.save_pretrained(str(out))
    tok.save_pretrained(str(out))
    (out / "classes.json").write_text(
        json.dumps({"label2id": LABEL2ID, "id2label": ID2LABEL}, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "history.json").write_text(
        json.dumps(trainer.state.log_history, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n=== RESULT ===")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print(f"\nСохранено: {out}")


if __name__ == "__main__":
    main()