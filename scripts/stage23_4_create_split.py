"""Stage 23.4 — group-aware stratified train/validation split (Split A) из v5.

Правила группировки (event-level):
- валидный group_id -> одна группа;
- a8d41c0f7126 (3 разных события) -> 3 отдельные singleton-группы;
- пустой group_id -> singleton по article_id, КРОМЕ пары 924/958
  (общий собственный признак: Греф + Сбер + рекордная прибыль) -> одна группа;
- 2385/2659 и 350/388 остаются раздельными (только общие слова) -> остаточный риск в отчёте.

Split: stratified 80/20 по majority-классу группы, seed=42.
Независимый test (90) НЕ участвует.
v1–v5 и test не изменяются.
"""

import csv
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data/processed"
SEED = 42
VAL_FRAC = 0.20
CLASSES = ["negative", "neutral", "positive"]

# a8d41c0f7126 — 3 разных события (не одна группа)
A8D_SPLIT = {"2732", "2690", "2161"}
# 924/958 — один event (Греф/Сбер/рекордная прибыль)
MERGE_PAIR = {"924", "958"}


def load(p):
    return list(csv.DictReader(open(p, encoding="utf-8")))


def group_key(r):
    aid = r["article_id"]
    gid = r["group_id"]
    if not gid:
        if aid in MERGE_PAIR:
            return "FALLBACK:924+958"
        return "FALLBACK:" + aid
    if gid.startswith("a8d41c0f7126"):
        return "A8DSPLIT:" + aid
    return "GID:" + gid


def main():
    v5 = load(PROC / "moodnews_manual_dataset_v5.csv")
    assert len(v5) == 551, len(v5)

    # группы
    groups = defaultdict(list)
    for r in v5:
        groups[group_key(r)].append(r)

    # majority-класс группы (после regroup все группы одноклассовые)
    gclass = {}
    for k, v in groups.items():
        labs = Counter(x["manual_label"] for x in v)
        gclass[k] = labs.most_common(1)[0][0]
        assert len(labs) == 1, f"mixed group {k}: {labs}"

    # детерминированный порядок: сортировка по ключу, затем shuffle(seed)
    rng = random.Random(SEED)
    by_cls = defaultdict(list)
    for k in sorted(groups.keys()):
        by_cls[gclass[k]].append(k)

    train_keys, val_keys = [], []
    for c in CLASSES:
        ks = by_cls[c][:]
        rng.shuffle(ks)
        n_val = max(1, round(len(ks) * VAL_FRAC))
        val_keys.extend(ks[:n_val])
        train_keys.extend(ks[n_val:])

    train = [r for k in train_keys for r in groups[k]]
    val = [r for k in val_keys for r in groups[k]]
    rng.shuffle(train)
    rng.shuffle(val)

    cols = list(v5[0].keys())
    for name, rows in [("stage23_4_train.csv", train),
                       ("stage23_4_validation.csv", val)]:
        with open(PROC / name, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=cols)
            w.writeheader()
            w.writerows(rows)

    # ---- checks ----
    def ids(rs): return {r["article_id"] for r in rs}
    def txt(rs): return {r["text"].strip() for r in rs}
    def grps(rs): return {group_key(r) for r in rs}
    tr_i, va_i = ids(train), ids(val)
    tr_t, va_t = txt(train), txt(val)
    tr_g, va_g = grps(train), grps(val)
    test = [r for r in load(PROC / "stage20_independent_test.csv")
            if r["title"].strip() and r["text"].strip()
            and r["manual_label"] in CLASSES]
    te_i, te_t = ids(test), txt(test)
    te_g = {r["group_id"] for r in test if r["group_id"]}

    print("train:", len(train), dict(Counter(r["manual_label"] for r in train)))
    print("val:", len(val), dict(Counter(r["manual_label"] for r in val)))
    print("train groups:", len(tr_g), "| val groups:", len(va_g))
    print("sum:", len(train) + len(val))
    print("LEAK id  tr∩va:", len(tr_i & va_i), "| tr∩te:", len(tr_i & te_i), "| va∩te:", len(va_i & te_i))
    print("LEAK txt tr∩va:", len(tr_t & va_t), "| tr∩te:", len(tr_t & te_t), "| va∩te:", len(va_t & te_t))
    print("LEAK grp tr∩va:", len(tr_g & va_g))
    print("LEAK v5grp∩testgrp:", len({r['group_id'] for r in v5 if r['group_id']} & te_g))
    print("all 3 classes in train:", set(r['manual_label'] for r in train) == set(CLASSES))
    print("all 3 classes in val:", set(r['manual_label'] for r in val) == set(CLASSES))
    print("a8d split across:", {a: ('train' if a in tr_i else 'val') for a in A8D_SPLIT})
    print("924/958 same fold:", (('924' in tr_i) == ('958' in tr_i)))

    # reproducibility: recompute keys with fresh seed
    rng2 = random.Random(SEED)
    by_cls2 = defaultdict(list)
    for k in sorted(groups.keys()):
        by_cls2[gclass[k]].append(k)
    tk2, vk2 = [], []
    for c in CLASSES:
        ks = by_cls2[c][:]
        rng2.shuffle(ks)
        n_val = max(1, round(len(ks) * VAL_FRAC))
        vk2.extend(ks[:n_val]); tk2.extend(ks[n_val:])
    print("reproducible (same keys):", set(tk2) == set(train_keys) and set(vk2) == set(val_keys))

    meta = {
        "seed": SEED, "val_frac": VAL_FRAC,
        "train_rows": len(train), "val_rows": len(val),
        "train_dist": dict(Counter(r["manual_label"] for r in train)),
        "val_dist": dict(Counter(r["manual_label"] for r in val)),
        "train_groups": len(tr_g), "val_groups": len(va_g),
        "effective_groups": len(groups),
        "a8d_split": {a: ('train' if a in tr_i else 'val') for a in A8D_SPLIT},
        "merge_pair_924_958_same_fold": (('924' in tr_i) == ('958' in tr_i)),
    }
    with open(PROC / "stage23_4_split_meta.json", "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    print("meta:", PROC / "stage23_4_split_meta.json")


if __name__ == "__main__":
    main()