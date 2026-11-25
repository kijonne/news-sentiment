"""Build a large Russian 3-class sentiment dataset for RuBERT.

Downloads verified Hugging Face Russian sentiment datasets, normalises them to
the project schema (text + label in {positive, negative, neutral}), merges with
the labelled moodnews export, deduplicates, optionally balances classes, and
writes train/validation/test CSV files plus a report.

Usage:
    python scripts/dataset/build_big_dataset.py \
        --max-per-class 20000 \
        --out-dir data/processed
"""
import argparse
import csv
import json
import random
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from common import normalize_text, normalize_label, sha256_text  # noqa: E402

TARGET_LABELS = ("positive", "negative", "neutral")


def _text_field(row):
    for k in ("text", "content", "sentence", "body", "article"):
        v = row.get(k)
        if v and str(v).strip():
            return str(v)
    return ""


def _label_field(row):
    for k in ("label", "sentiment", "sentiment_label", "class", "target"):
        if k in row and row[k] is not None:
            return row[k]
    return None


# (hf_id, split, max_rows or None). Label mapping handled by normalize_label.
HF_SOURCES = [
    ("DmitrySharonov/ru_sentiment_neg_pos_neutral", "train", None),
    ("Megnis/RuSentimentUnion", "train", None),
]


def fetch_hf(hf_id, split, max_rows, stats):
    from datasets import load_dataset

    print(f"[download] {hf_id} ({split}) ...", flush=True)
    ds = load_dataset(hf_id, split=split, streaming=True)
    out = []
    for i, row in enumerate(ds):
        text = _text_field(row)
        label = normalize_label(_label_field(row))
        text = normalize_text(text)
        if not text or label not in TARGET_LABELS:
            continue
        out.append({"text": text, "label": label, "source": hf_id})
        if max_rows and len(out) >= max_rows:
            break
        if (i + 1) % 20000 == 0:
            print(f"  ... {i + 1} rows scanned, {len(out)} kept", flush=True)
    stats[hf_id] = len(out)
    print(f"[download] {hf_id}: kept {len(out)}", flush=True)
    return out


def load_moodnews(path):
    if not Path(path).exists():
        return []
    rows = []
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            label = normalize_label(r.get("sentiment_label"))
            if label not in TARGET_LABELS:
                continue
            text = normalize_text(r.get("content") or r.get("summary") or r.get("title"))
            if not text:
                continue
            rows.append({
                "text": text,
                "label": label,
                "source": "moodnews_db",
                "title": normalize_text(r.get("title")),
                "url": (r.get("url") or "").strip(),
                "published_at": (r.get("published_at") or "").strip(),
            })
    return rows


def dedup(records):
    seen = set()
    out = []
    for r in records:
        h = sha256_text(r["text"])
        if h in seen:
            continue
        seen.add(h)
        out.append(r)
    return out


def balance(records, max_per_class):
    if not max_per_class:
        return records
    by = {lab: [] for lab in TARGET_LABELS}
    for r in records:
        by[r["label"]].append(r)
    out = []
    for lab in TARGET_LABELS:
        rows = by[lab]
        if len(rows) > max_per_class:
            rows = rows[:max_per_class]
        out.extend(rows)
    return out


def split_records(records, seed, ratios):
    by = {lab: [] for lab in TARGET_LABELS}
    for r in records:
        by[r["label"]].append(r)
    rng = random.Random(seed)
    tr, va, te = [], [], []
    tr_r, va_r = ratios[0], ratios[0] + ratios[1]
    for lab, rows in by.items():
        rng.shuffle(rows)
        n = len(rows)
        i_tr = int(n * tr_r)
        i_va = int(n * va_r)
        tr.extend(rows[:i_tr])
        va.extend(rows[i_tr:i_va])
        te.extend(rows[i_va:])
    rng.shuffle(tr); rng.shuffle(va); rng.shuffle(te)
    return tr, va, te


def write_csv(path, rows, fields):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fields})


def write_report(path, all_rows, tr, va, te, stats):
    total = len(all_rows)
    labels = Counter(r["label"] for r in all_rows)
    sources = Counter(r["source"] for r in all_rows)
    lines = [
        "# Dataset Report (build_big_dataset)",
        "",
        f"- Total records: {total}",
        f"- Train: {len(tr)}, Validation: {len(va)}, Test: {len(te)}",
        "",
        "## Class distribution",
    ]
    for k in TARGET_LABELS:
        v = labels.get(k, 0)
        pct = (v / total * 100) if total else 0
        lines.append(f"- {k}: {v} ({pct:.1f}%)")
    lines.append("")
    lines.append("## By source")
    for k, v in sources.most_common():
        lines.append(f"- {k}: {v}")
    lines.append("")
    lines.append("## Download stats")
    for k, v in stats.items():
        lines.append(f"- {k}: {v} kept")
    lines.append("")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--moodnews", default="data/raw/moodnews_export.csv")
    ap.add_argument("--out-dir", default="data/processed")
    ap.add_argument("--max-per-class", type=int, default=20000,
                    help="Cap rows per class after merge (0 = no cap).")
    ap.add_argument("--max-per-source", type=int, default=40000,
                    help="Cap kept rows per HF source (0 = no cap).")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--train-ratio", type=float, default=0.8)
    ap.add_argument("--val-ratio", type=float, default=0.1)
    args = ap.parse_args()

    stats = {}
    records = []
    for hf_id, split, max_rows in HF_SOURCES:
        cap = args.max_per_source or None
        try:
            records.extend(fetch_hf(hf_id, split, cap, stats))
        except Exception as e:  # noqa: BLE001
            print(f"[warn] failed {hf_id}: {type(e).__name__}: {e}", flush=True)
    records.extend(load_moodnews(args.moodnews))

    before = len(records)
    records = dedup(records)
    print(f"[merge] {before} -> {len(records)} after dedup", flush=True)
    records = balance(records, args.max_per_class)
    print(f"[balance] {len(records)} after cap", flush=True)
    if len(records) < 30:
        raise SystemExit("Insufficient data (<30). Check network / dataset access.")

    tr, va, te = split_records(
        records, args.seed, (args.train_ratio, args.val_ratio)
    )
    out = Path(args.out_dir)
    write_csv(out / "train.csv", tr, ["text", "label"])
    write_csv(out / "validation.csv", va, ["text", "label"])
    write_csv(out / "test.csv", te, ["text", "label"])
    write_csv(out / "news_sentiment_cleaned.csv", records,
              ["text", "label", "source"])
    write_report(out.parent / "reports" / "dataset_report.md",
                 records, tr, va, te, stats)
    print(f"[done] wrote train/val/test to {out}", flush=True)


if __name__ == "__main__":
    main()