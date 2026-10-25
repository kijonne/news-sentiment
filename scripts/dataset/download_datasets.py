import argparse
import json
from pathlib import Path

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", required=True, help="Hugging Face dataset id, e.g. org/name")
    ap.add_argument("--split", default="train")
    ap.add_argument("--output", default=None)
    args = ap.parse_args()
    try:
        from datasets import load_dataset
    except ImportError:
        raise SystemExit("datasets library not installed. pip install datasets")
    ds = load_dataset(args.dataset, split=args.split)
    out = Path(args.output) if args.output else Path("data/raw") / (args.dataset.replace("/", "__") + ".jsonl")
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        for row in ds:
            f.write(json.dumps(dict(row), ensure_ascii=False, default=str) + "\n")
    print(f"Downloaded {len(ds)} rows from {args.dataset} ({args.split}) to {out}")
    print("Columns:", ds.column_names)
    print("First row sample:", json.dumps(dict(ds[0]), ensure_ascii=False, default=str)[:500])

if __name__ == "__main__":
    main()
