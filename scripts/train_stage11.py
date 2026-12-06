"""Stage 11 — экспериментальное дообучение RuBERT-tiny2 на заголовках новостей.

Использует ТОЛЬКО:
  - title  (заголовок)
  - manual_label (метка первого аннотатора)

Разбиение train/validation — стратифицированное, с фиксированным seed,
без дублирования заголовков между выборками.

Все артефакты сохраняются в models/experiments/stage11/ (изолированно от
действующей модели models/rubert-news-sentiment).
"""

import argparse
import csv
import json
import os
import random
from collections import Counter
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
from sklearn.model_selection import train_test_split
from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
    EarlyStoppingCallback,
    Trainer,
    TrainingArguments,
)

LABEL2ID = {"negative": 0, "neutral": 1, "positive": 2}
ID2LABEL = {v: k for k, v in LABEL2ID.items()}
LABELS = ["negative", "neutral", "positive"]


def load_rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def set_seed(seed):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pilot", default="data/processed/pilot_manual_labeling.csv")
    ap.add_argument("--model", default="models/rubert-news-sentiment")
    ap.add_argument("--output", default="models/experiments/stage11")
    ap.add_argument("--val-size", type=float, default=0.20)
    ap.add_argument("--max-length", type=int, default=128)
    ap.add_argument("--batch-size", type=int, default=8)
    ap.add_argument("--epochs", type=int, default=10)
    ap.add_argument("--lr", type=float, default=2e-5)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--patience", type=int, default=2)
    args = ap.parse_args()

    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)

    set_seed(args.seed)
    os.environ.setdefault("PYTHONHASHSEED", str(args.seed))

    # --- 1. Загрузка и фильтрация ---
    rows = load_rows(args.pilot)
    data = []
    for r in rows:
        title = (r.get("title") or "").strip()
        label = (r.get("manual_label") or "").strip().lower()
        if title and label in LABEL2ID:
            data.append({"article_id": r.get("article_id", ""), "title": title, "label": label})

    dist = Counter(d["label"] for d in data)
    print(f"Загружено размеченных примеров: {len(data)}")
    print(f"Распределение: {dict(dist)}")
    if len(data) < 10:
        raise SystemExit("Недостаточно размеченных примеров (<10).")

    # --- 2. Стратифицированное разбиение без утечки заголовков ---
    titles = [d["title"] for d in data]
    assert len(titles) == len(set(titles)), "Обнаружены дубликаты заголовков!"
    train, val = train_test_split(
        data,
        test_size=args.val_size,
        stratify=[d["label"] for d in data],
        random_state=args.seed,
    )
    # Гарантия отсутствия пересечения заголовков
    assert not (set(d["title"] for d in train) & set(d["title"] for d in val))

    for split, name in ((train, "train_split.csv"), (val, "val_split.csv")):
        with open(out / name, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["article_id", "title", "label"])
            w.writeheader()
            w.writerows(split)

    split_meta = {
        "seed": args.seed,
        "n_total": len(data),
        "n_train": len(train),
        "n_val": len(val),
        "val_size": args.val_size,
        "train_dist": dict(Counter(d["label"] for d in train)),
        "val_dist": dict(Counter(d["label"] for d in val)),
        "title_overlap": 0,
    }
    (out / "split_meta.json").write_text(
        json.dumps(split_meta, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Train: {len(train)} {dict(Counter(d['label'] for d in train))}")
    print(f"Val:   {len(val)} {dict(Counter(d['label'] for d in val))}")

    # --- 3. Токенизация (только заголовки) ---
    tok = AutoTokenizer.from_pretrained(args.model)

    def to_ds(split):
        ds = Dataset.from_dict(
            {"text": [d["title"] for d in split], "label": [LABEL2ID[d["label"]] for d in split]}
        )
        return ds.map(
            lambda b: tok(b["text"], truncation=True, padding="max_length", max_length=args.max_length),
            batched=True,
        )

    train_ds = to_ds(train)
    val_ds = to_ds(val)

    # --- 4. Модель ---
    model = AutoModelForSequenceClassification.from_pretrained(
        args.model, num_labels=3, id2label=ID2LABEL, label2id=LABEL2ID
    )

    def compute_metrics(p):
        preds = p.predictions.argmax(-1)
        return {
            "accuracy": accuracy_score(p.label_ids, preds),
            "macro_f1": f1_score(p.label_ids, preds, average="macro"),
        }

    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"Устройство обучения: {device}")

    training_args = TrainingArguments(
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

    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=train_ds,
        eval_dataset=val_ds,
        compute_metrics=compute_metrics,
        callbacks=[EarlyStoppingCallback(early_stopping_patience=args.patience)],
    )

    trainer.train()

    # --- 5. Финальная оценка лучшей модели на validation ---
    metrics = trainer.evaluate()
    preds = trainer.predict(val_ds)
    y_true = preds.label_ids
    y_pred = preds.predictions.argmax(-1)

    p, rec, f1, sup = precision_recall_fscore_support(
        y_true, y_pred, labels=[0, 1, 2], zero_division=0
    )
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1, 2]).tolist()

    report = {
        "n_val": len(val),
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
    }

    # --- 6. Сохранение артефактов ---
    model.save_pretrained(str(out))
    tok.save_pretrained(str(out))

    (out / "classes.json").write_text(
        json.dumps({"label2id": LABEL2ID, "id2label": ID2LABEL}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (out / "args.json").write_text(
        json.dumps(
            {
                "script": "train_stage11.py",
                "pilot": args.pilot,
                "base_model": args.model,
                "seed": args.seed,
                "max_length": args.max_length,
                "batch_size": args.batch_size,
                "epochs_requested": args.epochs,
                "epochs_effective": trainer.state.epoch,
                "learning_rate": args.lr,
                "early_stopping_patience": args.patience,
                "val_size": args.val_size,
                "device": device,
                "cuda_available": torch.cuda.is_available(),
                "gpu_name": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
                "torch_version": torch.__version__,
                "transformers_version": __import__("transformers").__version__,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    (out / "history.json").write_text(
        json.dumps(trainer.state.log_history, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (out / "metrics.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print("\n=== Метрики (validation) ===")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print(f"\nАртефакты сохранены в: {out}")


if __name__ == "__main__":
    main()