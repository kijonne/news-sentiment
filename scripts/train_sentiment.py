import argparse, json, random, os, sys
from pathlib import Path
import torch
from datasets import Dataset
from transformers import AutoTokenizer, AutoModelForSequenceClassification, TrainingArguments, Trainer
from sklearn.metrics import accuracy_score, f1_score

LABEL2ID = {"negative": 0, "neutral": 1, "positive": 2}
ID2LABEL = {v: k for k, v in LABEL2ID.items()}

def load_csv(path):
    import csv
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--train", default="data/processed/train.csv")
    ap.add_argument("--val", default="data/processed/validation.csv")
    ap.add_argument("--model", default="cointegrated/rubert-tiny2")
    ap.add_argument("--output", default="models/rubert-news-sentiment")
    ap.add_argument("--max-length", type=int, default=256)
    ap.add_argument("--batch-size", type=int, default=8)
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--lr", type=float, default=2e-5)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    random.seed(args.seed)
    torch.manual_seed(args.seed)

    train_rows = [r for r in load_csv(args.train) if (r.get("label") or "").strip().lower() in LABEL2ID]
    val_rows = [r for r in load_csv(args.val) if (r.get("label") or "").strip().lower() in LABEL2ID]
    if len(train_rows) < 10:
        raise SystemExit("Insufficient labeled training examples (need >=10).")

    def to_ds(rows):
        return Dataset.from_dict({
            "text": [r["text"] for r in rows],
            "label": [LABEL2ID[r["label"].strip().lower()] for r in rows],
        })

    tok = AutoTokenizer.from_pretrained(args.model)
    def tokenize(batch):
        return tok(batch["text"], truncation=True, padding="max_length", max_length=args.max_length)
    train_ds = to_ds(train_rows).map(tokenize, batched=True)
    val_ds = to_ds(val_rows).map(tokenize, batched=True)

    model = AutoModelForSequenceClassification.from_pretrained(args.model, num_labels=3, id2label=ID2LABEL, label2id=LABEL2ID)
    def compute_metrics(p):
        preds = p.predictions.argmax(-1)
        return {"accuracy": accuracy_score(p.label_ids, preds), "macro_f1": f1_score(p.label_ids, preds, average="macro")}

    training_args = TrainingArguments(
        output_dir=args.output + "_ckpt",
        num_train_epochs=args.epochs,
        per_device_train_batch_size=args.batch_size,
        per_device_eval_batch_size=args.batch_size,
        learning_rate=args.lr,
        eval_strategy="epoch",
        save_strategy="epoch",
        load_best_model_at_end=True,
        metric_for_best_model="macro_f1",
        seed=args.seed,
    )
    trainer = Trainer(model=model, args=training_args, train_dataset=train_ds, eval_dataset=val_ds, compute_metrics=compute_metrics)
    trainer.train()
    os.makedirs(args.output, exist_ok=True)
    model.save_pretrained(args.output)
    tok.save_pretrained(args.output)
    print("Saved to", args.output)

if __name__ == "__main__":
    main()
