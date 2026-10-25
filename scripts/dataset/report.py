import argparse
import json
from collections import Counter
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent))

def load_csv(path):
    import csv
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cleaned", default="data/processed/news_sentiment_cleaned.csv")
    ap.add_argument("--train", default="data/processed/train.csv")
    ap.add_argument("--val", default="data/processed/validation.csv")
    ap.add_argument("--test", default="data/processed/test.csv")
    ap.add_argument("--out", default="data/reports/dataset_report.md")
    args = ap.parse_args()

    cleaned = load_csv(args.cleaned)
    tr = load_csv(args.train); va = load_csv(args.val); te = load_csv(args.test)
    labels = Counter((r.get("label") or "unlabeled") for r in cleaned)
    sources = Counter(r.get("source") or "unknown" for r in cleaned)
    datasets = Counter(r.get("dataset") if "dataset" in r else "unknown" for r in cleaned)
    total = len(cleaned)
    lines = []
    lines.append("# Dataset Report")
    lines.append("")
    lines.append(f"- Total cleaned records: {total}")
    lines.append(f"- Train: {len(tr)}, Validation: {len(va)}, Test: {len(te)}")
    lines.append("")
    lines.append("## Class distribution (cleaned)")
    for k,v in labels.items():
        pct = (v/total*100) if total else 0
        lines.append(f"- {k}: {v} ({pct:.1f}%)")
    lines.append("")
    lines.append("## By source")
    for k,v in sources.items():
        lines.append(f"- {k}: {v}")
    lines.append("")
    lines.append("## Split class distributions")
    for name, d in [("train",tr),("validation",va),("test",te)]:
        c = Counter((r.get("label") or "unlabeled") for r in d)
        lines.append(f"- {name}: {dict(c)}")
    lines.append("")
    lines.append("## Limitations")
    lines.append("- Real data availability depends on DB export and verified HF datasets.")
    lines.append("- Predicted labels are unverified.")
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {args.out}")

if __name__ == "__main__":
    main()
