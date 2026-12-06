"""Stage 21 — разбиение v3 → train/val; независимый тест → test.

train/val: стратифицированное 85/15 по классам, seed 42.
test: валидные записи независимого теста (человеческие метки).
Проверка утечек: article_id / text / group_id.
"""

import csv
import random
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data/processed"
SEED = 42
VAL_FRAC = 0.15
CLASSES = ["negative", "neutral", "positive"]


def load(p):
    return list(csv.DictReader(open(p, encoding="utf-8")))


def main():
    v3 = load(PROC / "moodnews_manual_dataset_v3.csv")
    test_raw = load(PROC / "stage20_independent_test.csv")
    test = [r for r in test_raw
            if r["title"].strip() and r["text"].strip()
            and r["manual_label"] in CLASSES]

    rng = random.Random(SEED)
    by_cls = defaultdict(list)
    for r in v3:
        by_cls[r["manual_label"]].append(r)

    train, val = [], []
    for c in CLASSES:
        lst = by_cls[c][:]
        rng.shuffle(lst)
        n_val = max(1, round(len(lst) * VAL_FRAC))
        val.extend(lst[:n_val])
        train.extend(lst[n_val:])

    rng.shuffle(train)
    rng.shuffle(val)

    cols = ["article_id", "title", "text", "text_source", "source", "published_at",
            "topic", "manual_label", "origin_set", "label_origin", "group_id"]
    for name, rows in [("stage21_train.csv", train), ("stage21_validation.csv", val)]:
        with open(PROC / name, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=cols)
            w.writeheader()
            for r in rows:
                w.writerow({k: r.get(k, "") for k in cols})

    test_cols = ["article_id", "title", "text", "text_source", "source",
                 "published_at", "topic", "manual_label", "group_id"]
    with open(PROC / "stage21_test.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=test_cols)
        w.writeheader()
        for r in test:
            w.writerow({k: r.get(k, "") for k in test_cols})

    # leak checks
    tr_ids = {r["article_id"] for r in train}
    va_ids = {r["article_id"] for r in val}
    te_ids = {r["article_id"] for r in test}
    tr_txt = {r["text"].strip() for r in train}
    va_txt = {r["text"].strip() for r in val}
    te_txt = {r["text"].strip() for r in test}
    tr_grp = {r["group_id"] for r in train if r.get("group_id")}
    va_grp = {r["group_id"] for r in val if r.get("group_id")}
    te_grp = {r["group_id"] for r in test if r.get("group_id")}

    print("train:", len(train), dict(Counter(r["manual_label"] for r in train)))
    print("val:", len(val), dict(Counter(r["manual_label"] for r in val)))
    print("test:", len(test), dict(Counter(r["manual_label"] for r in test)))
    print("\nLEAK CHECKS:")
    print("  id  train∩val:", len(tr_ids & va_ids), "| train∩test:", len(tr_ids & te_ids), "| val∩test:", len(va_ids & te_ids))
    print("  text train∩val:", len(tr_txt & va_txt), "| train∩test:", len(tr_txt & te_txt), "| val∩test:", len(va_txt & te_txt))
    print("  group train∩val:", len(tr_grp & va_grp), "| train∩test:", len(tr_grp & te_grp), "| val∩test:", len(va_grp & te_grp))
    print("  test ∩ v3:", len(te_ids & {r['article_id'] for r in v3}))


if __name__ == "__main__":
    main()