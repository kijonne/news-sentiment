"""Stage 23.5 — controlled training experiment (rubert-tiny2) на Split A.

3 конфигурации, одинаковые train/val (stage23_4_*), вход=title, seed=42, batch 8,
max_length 256, epochs<=8, early stopping (patience 2), macro-F1 как критерий checkpoint.
Независимый test НЕ используется. v1–v5/Split A/production не изменяются.

A: lr 5e-5, class weights inverse-frequency (точная реализация Stage 21).
B: lr 2e-5, иначе идентично A.
C: lr 5e-5, class weights sqrt-inverse (умеренное усиление positive).
"""

import os

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

import csv
import json
import random
import shutil
import time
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
from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
    EarlyStoppingCallback,
    Trainer,
    TrainingArguments,
)

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data/processed"
MODELS = ROOT / "models/stage23_5"
BASE = "cointegrated/rubert-tiny2"

LABEL2ID = {"negative": 0, "neutral": 1, "positive": 2}
ID2LABEL = {v: k for k, v in LABEL2ID.items()}
LABELS = ["negative", "neutral", "positive"]

SEED = 42
EPOCHS = 8
BATCH = 8
MAXLEN = 256
PATIENCE = 2

CONFIGS = {
    "a": {"lr": 5e-5, "weights": "inverse"},
    "b": {"lr": 2e-5, "weights": "inverse"},
    "c": {"lr": 5e-5, "weights": "sqrt_inverse"},
}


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


def compute_weights(strategy, train_rows):
    cnt = Counter(LABEL2ID[r["manual_label"].strip().lower()] for r in train_rows)
    n = len(train_rows)
    if strategy == "inverse":
        w = [n / (3 * cnt[i]) for i in range(3)]
    elif strategy == "sqrt_inverse":
        raw = [(1.0 / cnt[i]) ** 0.5 for i in range(3)]
        m = sum(raw) / 3
        w = [x / m for x in raw]
    else:
        raise ValueError(strategy)
    return torch.tensor(w, dtype=torch.float), {LABELS[i]: round(w[i], 4) for i in range(3)}


def best_epoch(history):
    best, best_ep = -1.0, None
    for e in history:
        if "eval_macro_f1" in e:
            if e["eval_macro_f1"] > best:
                best, best_ep = e["eval_macro_f1"], e.get("epoch")
    return best_ep, round(best, 4)


def val_loss_at(history, epoch):
    for e in history:
        if e.get("epoch") == epoch and "eval_loss" in e:
            return round(e["eval_loss"], 4)
    return None


def run_config(name, cfg, train_rows, val_rows, tok):
    set_seed(SEED)
    out = MODELS / f"experiment_{name}"
    out.mkdir(parents=True, exist_ok=True)

    def to_ds(rows):
        ds = Dataset.from_dict({
            "text": [r["title"] for r in rows],
            "label": [LABEL2ID[r["manual_label"].strip().lower()] for r in rows],
        })
        return ds.map(lambda b: tok(b["text"], truncation=True, padding="max_length", max_length=MAXLEN), batched=True)

    train_ds = to_ds(train_rows)
    val_ds = to_ds(val_rows)

    model = AutoModelForSequenceClassification.from_pretrained(
        BASE, num_labels=3, id2label=ID2LABEL, label2id=LABEL2ID
    )
    class_weights, w_dict = compute_weights(cfg["weights"], train_rows)
    print(f"[{name}] lr={cfg['lr']} weights={cfg['weights']} -> {w_dict}")

    def compute_metrics(p):
        preds = p.predictions.argmax(-1)
        return {"accuracy": accuracy_score(p.label_ids, preds),
                "macro_f1": f1_score(p.label_ids, preds, average="macro")}

    ta = TrainingArguments(
        output_dir=str(out / "checkpoint"),
        num_train_epochs=EPOCHS,
        per_device_train_batch_size=BATCH,
        per_device_eval_batch_size=BATCH,
        learning_rate=cfg["lr"],
        eval_strategy="epoch",
        save_strategy="epoch",
        save_total_limit=1,
        load_best_model_at_end=True,
        metric_for_best_model="macro_f1",
        greater_is_better=True,
        seed=SEED,
        data_seed=SEED,
        logging_strategy="epoch",
        report_to=[],
    )

    if torch.cuda.is_available():
        torch.cuda.reset_peak_memory_stats()

    trainer = WeightedTrainer(
        model=model, args=ta, train_dataset=train_ds, eval_dataset=val_ds,
        compute_metrics=compute_metrics,
        callbacks=[EarlyStoppingCallback(early_stopping_patience=PATIENCE)],
        class_weights=class_weights,
    )

    t0 = time.time()
    trainer.train()
    train_time = round(time.time() - t0, 1)

    vp = trainer.predict(val_ds)
    vy = vp.label_ids
    yp = vp.predictions.argmax(-1)
    p, rec, f1, sup = precision_recall_fscore_support(vy, yp, labels=[0, 1, 2], zero_division=0)
    be, be_f1 = best_epoch(trainer.state.log_history)
    vloss = val_loss_at(trainer.state.log_history, be)

    peak_vram = None
    if torch.cuda.is_available():
        peak_vram = round(torch.cuda.max_memory_allocated() / 1e9, 3)

    # save best model only; remove intermediate checkpoints
    model.save_pretrained(str(out))
    tok.save_pretrained(str(out))
    (out / "classes.json").write_text(json.dumps({"label2id": LABEL2ID, "id2label": ID2LABEL}, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "history.json").write_text(json.dumps(trainer.state.log_history, ensure_ascii=False, indent=2), encoding="utf-8")
    ckpt_dir = out / "checkpoint"
    if ckpt_dir.exists():
        shutil.rmtree(ckpt_dir)

    result = {
        "config": {
            "name": name, "lr": cfg["lr"], "weights_strategy": cfg["weights"],
            "class_weights": w_dict, "batch_size": BATCH, "max_length": MAXLEN,
            "epochs_requested": EPOCHS, "epochs_effective": round(trainer.state.epoch, 2),
            "patience": PATIENCE, "seed": SEED, "base_model": BASE, "input_field": "title",
            "label_field": "manual_label", "n_train": len(train_rows), "n_val": len(val_rows),
        },
        "val_metrics": {
            "accuracy": round(float(accuracy_score(vy, yp)), 4),
            "macro_f1": round(float(f1_score(vy, yp, average="macro")), 4),
            "per_class": {LABELS[i]: {"precision": round(float(p[i]), 4), "recall": round(float(rec[i]), 4),
                                       "f1": round(float(f1[i]), 4), "support": int(sup[i])} for i in range(3)},
            "confusion_matrix": confusion_matrix(vy, yp, labels=[0, 1, 2]).tolist(),
            "confusion_matrix_labels": LABELS,
            "pred_dist": {LABELS[i]: int(sum(1 for v in yp if v == i)) for i in range(3)},
            "true_dist": {LABELS[i]: int(sum(1 for v in vy if v == i)) for i in range(3)},
            "best_epoch": be, "best_macro_f1": be_f1, "val_loss_at_best": vloss,
        },
        "train_time_sec": train_time,
        "peak_vram_gb": peak_vram,
    }
    (out / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    # collect val predictions
    preds_rows = []
    for r, t, pr in zip(val_rows, vy, yp):
        preds_rows.append({"config": name, "article_id": r["article_id"], "title": r["title"],
                           "true_label": LABELS[t], "pred_label": LABELS[pr]})
    print(f"[{name}] done: acc={result['val_metrics']['accuracy']} macroF1={result['val_metrics']['macro_f1']} "
          f"best_ep={be} time={train_time}s vram={peak_vram}GB")
    return result, preds_rows


def main():
    MODELS.mkdir(parents=True, exist_ok=True)
    train_rows = load_csv(PROC / "stage23_4_train.csv")
    val_rows = load_csv(PROC / "stage23_4_validation.csv")
    assert len(train_rows) == 441 and len(val_rows) == 110

    tok = AutoTokenizer.from_pretrained(BASE)
    all_results, all_preds = {}, []
    for name, cfg in CONFIGS.items():
        res, preds = run_config(name, cfg, train_rows, val_rows, tok)
        all_results[name] = res
        all_preds.extend(preds)

    # metrics json
    out_metrics = ROOT / "data/reports/stage23_5_metrics.json"
    out_metrics.parent.mkdir(parents=True, exist_ok=True)
    out_metrics.write_text(json.dumps(all_results, ensure_ascii=False, indent=2), encoding="utf-8")

    # predictions csv
    pred_path = PROC / "stage23_5_validation_predictions.csv"
    with open(pred_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["config", "article_id", "title", "true_label", "pred_label"])
        w.writeheader()
        w.writerows(all_preds)

    # summary table
    print("\n=== SUMMARY (validation) ===")
    print(f"{'exp':4} {'ep':>3} {'acc':>6} {'macroF1':>8} {'negF1':>6} {'neuF1':>6} {'posF1':>6}")
    for n, r in all_results.items():
        m = r["val_metrics"]; pc = m["per_class"]
        print(f"{n:4} {str(m['best_epoch']):>3} {m['accuracy']:>6} {m['macro_f1']:>8} "
              f"{pc['negative']['f1']:>6} {pc['neutral']['f1']:>6} {pc['positive']['f1']:>6}")
    print("\nmetrics:", out_metrics)
    print("preds:", pred_path)


if __name__ == "__main__":
    main()