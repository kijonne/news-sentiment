import argparse
import csv
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent))
from common import normalize_text, normalize_label, write_csv, write_jsonl, sha256_text, group_key, VALID_REVIEW_STATUSES

FIELDS = ["text","label","title","url","source","published_at","label_source","original_label","review_status","group_id","article_id","dataset"]

def record_from_moodnews(r):
    text = r.get("content") or r.get("summary") or ""
    text = normalize_text(text)
    title = normalize_text(r.get("title"))
    if not text:
        text = title
        title_only = True
    else:
        title_only = False
    label = normalize_label(r.get("sentiment_label"))
    return {
        "text": text,
        "label": label if label else "",
        "title": title,
        "url": (r.get("url") or "").strip(),
        "source": (r.get("source") or "").strip(),
        "published_at": (r.get("published_at") or "").strip(),
        "label_source": "moodnews_db" if label else "",
        "original_label": r.get("sentiment_label") or "",
        "review_status": "reviewed" if label else "unlabeled",
        "group_id": group_key(title, text, r.get("source"), r.get("published_at")),
        "article_id": r.get("article_id") or "",
        "dataset": "moodnews",
        "title_only": title_only,
    }

def record_from_generic(r, dataset_name):
    # Try common fields
    title = normalize_text(r.get("title") or r.get("headline") or r.get("text") or "")
    text = normalize_text(r.get("text") or r.get("content") or r.get("article") or r.get("body") or "")
    if not text:
        text = title
    label_raw = r.get("label") or r.get("sentiment") or r.get("class") or r.get("target")
    label = normalize_label(label_raw)
    url = (r.get("url") or r.get("link") or "").strip()
    source = (r.get("source") or r.get("domain") or dataset_name).strip()
    published = (r.get("published_at") or r.get("date") or r.get("created_at") or "").strip()
    return {
        "text": text,
        "label": label if label else "",
        "title": title,
        "url": url,
        "source": source,
        "published_at": published,
        "label_source": dataset_name if label else "",
        "original_label": "" if label_raw is None else str(label_raw),
        "review_status": "reviewed" if label else "unlabeled",
        "group_id": group_key(title, text, source, published),
        "article_id": r.get("id") or r.get("article_id") or "",
        "dataset": dataset_name,
        "title_only": False,
    }

def load_file(path):
    p = Path(path)
    if p.suffix == ".jsonl":
        with open(p, encoding="utf-8") as f:
            return [json.loads(x) for x in f if x.strip()]
    if p.suffix == ".csv":
        with open(p, newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))
    return []

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--inputs", nargs="+", required=True)
    ap.add_argument("--output", default="data/interim/merged.jsonl")
    args = ap.parse_args()
    records = []
    for inp in args.inputs:
        p = Path(inp)
        dataset_name = p.stem
        data = load_file(inp)
        for r in data:
            if "article_id" in r and "content" in r or "sentiment_label" in r:
                rec = record_from_moodnews(r)
            else:
                rec = record_from_generic(r, dataset_name)
            # reject empty text
            if not rec["text"].strip():
                continue
            # reject unknown labels only if present and not mappable: keep blank
            if rec["original_label"] and rec["label"] == "" and rec["original_label"].strip().lower() not in ("", "none"):
                # mark as invalid label but keep for review? We keep with blank label and review_status unlabeled
                rec["review_status"] = "unlabeled"
            records.append(rec)
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    write_jsonl(out, records)
    # also csv
    csv_out = out.with_suffix(".csv")
    write_csv(csv_out, records, FIELDS + ["title_only"])
    print(f"Merged {len(records)} records -> {out}")

if __name__ == "__main__":
    main()
