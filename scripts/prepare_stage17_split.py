"""Stage 17 (Phase 5) — разбиение на train/validation/test.

Правила:
  - Stage 14 test (45) НЕ трогается и НЕ попадает в train/val/test Stage 17.
  - stage17_test — независимый тест из Stage 15 (60, стратифицировано).
  - остальное (395) → train/val (80/20, стратифицировано).
  - одинаковые события (group_id) не разрываются между разбиениями.
  - фиксированный seed.
"""

import csv
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

from sklearn.model_selection import train_test_split

SEED = 42
ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data/processed"
REP = ROOT / "data/reports"


def load(p):
    with open(ROOT / p, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows, cols):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)


def main():
    random.seed(SEED)
    v1 = load("data/processed/moodnews_manual_dataset_v1.csv")
    s14test = load("data/processed/stage14_test.csv")
    cols = list(v1[0].keys())

    ids45 = {r["article_id"] for r in s14test}
    pool = [r for r in v1 if r["article_id"] not in ids45]
    assert len(pool) == 455, len(pool)

    # --- stage17_test: 60 из Stage 15 (стратифицировано) ---
    s15 = [r for r in pool if r["origin_set"] == "stage15"]
    _, test17 = train_test_split(
        s15, test_size=0.30, stratify=[r["manual_label"] for r in s15], random_state=SEED
    )
    assert len(test17) == 60, len(test17)
    test_ids = {r["article_id"] for r in test17}

    remaining = [r for r in pool if r["article_id"] not in test_ids]  # 395

    # --- события с >1 записью: не разрывать (напр. группа a8d41c0f) ---
    grp = Counter(r["group_id"] for r in remaining if r["group_id"])
    multi = {g for g, c in grp.items() if c > 1}
    multi_rows = [r for r in remaining if r["group_id"] in multi]
    singles = [r for r in remaining if r["group_id"] not in multi]

    tr_s, va_s = train_test_split(
        singles, test_size=0.20, stratify=[r["manual_label"] for r in singles], random_state=SEED
    )
    train = tr_s + multi_rows  # multi-группа целиком в train
    val = va_s

    # --- проверки целостности ---
    def texts(rows):
        return {(r.get("text") or r.get("title") or "").strip() for r in rows}

    def groups(rows):
        return {r["group_id"] for r in rows if r["group_id"]}

    assert not (texts(train) & texts(val))
    assert not (texts(train) & texts(test17))
    assert not (texts(val) & texts(test17))
    assert not (texts(train) & texts(s14test))
    assert not (texts(val) & texts(s14test))
    assert not (texts(test17) & texts(s14test))
    assert not (groups(train) & groups(val))
    assert not (groups(train) & groups(test17))
    assert not (groups(val) & groups(test17))

    write_csv(PROC / "stage17_train.csv", train, cols)
    write_csv(PROC / "stage17_validation.csv", val, cols)
    write_csv(PROC / "stage17_test.csv", test17, cols)

    def dist(rows, key):
        return dict(Counter(r[key] for r in rows))

    stats = {
        "seed": SEED,
        "stage14_test_held_out": len(ids45),
        "n_train": len(train), "n_val": len(val), "n_test": len(test17),
        "train_by_label": dist(train, "manual_label"),
        "val_by_label": dist(val, "manual_label"),
        "test_by_label": dist(test17, "manual_label"),
        "train_by_origin": dist(train, "origin_set"),
        "val_by_origin": dist(val, "origin_set"),
        "test_by_origin": dist(test17, "origin_set"),
        "text_leakage": 0, "event_leakage": 0,
        "multi_group_in_train": sorted(multi),
    }
    (REP / "stage17_split_stats.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()