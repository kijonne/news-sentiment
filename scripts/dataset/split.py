import argparse
import json
import random
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent))
from common import write_csv

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="data/processed/news_sentiment_cleaned.csv")
    ap.add_argument("--train", default="data/processed/train.csv")
    ap.add_argument("--val", default="data/processed/validation.csv")
    ap.add_argument("--test", default="data/processed/test.csv")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--train-ratio", type=float, default=0.8)
    ap.add_argument("--val-ratio", type=float, default=0.1)
    args = ap.parse_args()

    rows = []
    p = Path(args.input)
    if p.suffix == ".jsonl":
        with open(p, encoding="utf-8") as f:
            rows = [json.loads(x) for x in f if x.strip()]
    else:
        import csv
        with open(p, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))

    # group records
    groups = {}
    for r in rows:
        groups.setdefault(r.get("group_id") or r.get("text"), []).append(r)

    group_ids = list(groups.keys())
    # determine a label per group (majority among labeled)
    def group_label(gid):
        labels = [ (r.get("label") or "").strip() for r in groups[gid] ]
        labels = [l for l in labels if l]
        if not labels:
            return "unlabeled"
        return max(set(labels), key=labels.count)

    # stratify by group label where possible
    random.seed(args.seed)
    # simple: shuffle groups, then split counts
    # group by label
    by_label = {}
    for gid in group_ids:
        by_label.setdefault(group_label(gid), []).append(gid)

    train_g, val_g, test_g = [], [], []
    for lab, gids in by_label.items():
        random.shuffle(gids)
        n = len(gids)
        n_train = int(n * args.train_ratio)
        n_val = int(n * args.val_ratio)
        train_g += gids[:n_train]
        val_g += gids[n_train:n_train+n_val]
        test_g += gids[n_train+n_val:]

    def expand(gids):
        out = []
        for gid in gids:
            for r in groups[gid]:
                out.append({"text": r["text"], "label": r.get("label","")})
        return out

    tr, va, te = expand(train_g), expand(val_g), expand(test_g)
    for path, data in [(args.train, tr),(args.val, va),(args.test, te)]:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        write_csv(path, data, ["text","label"])
    print(f"train={len(tr)} val={len(va)} test={len(te)} groups={len(groups)}")

if __name__ == "__main__":
    main()
