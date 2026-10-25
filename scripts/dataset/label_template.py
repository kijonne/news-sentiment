import argparse
import csv
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent))
from common import normalize_text, write_csv, write_jsonl

FIELDS = ["text","label","title","url","source","published_at","label_source","original_label","review_status","group_id"]

def try_predict(texts):
    try:
        from transformers import pipeline
        pipe = pipeline("text-classification", model="seara/rubert-tiny2-russian-sentiment")
    except Exception as e:
        print(f"Prediction unavailable: {e}")
        return [None]*len(texts)
    out = []
    for t in texts:
        try:
            r = pipe(t[:512])[0]
            raw = r.get("label","").lower()
            mapping = {"positive":"positive","negative":"negative","neutral":"neutral",
                       "label_0":"negative","label_1":"neutral","label_2":"positive"}
            out.append(mapping.get(raw))
        except Exception:
            out.append(None)
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="data/interim/merged.jsonl")
    ap.add_argument("--output", default="data/processed/news_sentiment.csv")
    ap.add_argument("--predict", action="store_true")
    args = ap.parse_args()
    rows = []
    with open(args.input, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                rows.append(json.loads(line))
    preds = try_predict([r["text"] for r in rows]) if args.predict else [None]*len(rows)
    for r, p in zip(rows, preds):
        if not r.get("label") and p:
            r["label"] = p
            r["label_source"] = "rubert_tiny2_predicted"
            r["review_status"] = "predicted"
        r["review_status"] = r.get("review_status") or "unlabeled"
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    write_csv(args.output, rows, FIELDS)
    write_jsonl(Path(args.output).with_suffix(".jsonl"), rows)
    print(f"Wrote {len(rows)} records to {args.output}")

if __name__ == "__main__":
    main()
