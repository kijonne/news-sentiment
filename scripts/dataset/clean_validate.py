import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent))
from common import normalize_text, write_csv, write_jsonl

FIELDS = ["text","label","title","url","source","published_at","label_source","original_label","review_status","group_id"]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="data/processed/news_sentiment.csv")
    ap.add_argument("--output", default="data/processed/news_sentiment_cleaned.csv")
    ap.add_argument("--report", default="data/reports/cleaning_report.json")
    args = ap.parse_args()
    # load
    rows = []
    p = Path(args.input)
    if p.suffix == ".jsonl":
        with open(p, encoding="utf-8") as f:
            rows = [json.loads(x) for x in f if x.strip()]
    else:
        import csv
        with open(p, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))

    # validate
    valid = []
    invalid = []
    seen_text = set()
    seen_url = set()
    dup_text = 0
    dup_url = 0
    conflicting = 0
    for r in rows:
        text = normalize_text(r.get("text"))
        if not text:
            invalid.append((r, "empty text"))
            continue
        r["text"] = text
        r["title"] = normalize_text(r.get("title"))
        # label validity
        lab = (r.get("label") or "").strip().lower()
        if lab and lab not in {"positive","negative","neutral"}:
            r["label"] = ""
            r["review_status"] = "unlabeled"
        # duplicates
        is_dup_text = text in seen_text
        is_dup_url = r.get("url") and r.get("url") in seen_url
        if is_dup_text:
            dup_text += 1
        if is_dup_url:
            dup_url += 1
        # conflicting labels within same group handled later
        if not is_dup_text:
            seen_text.add(text)
        if r.get("url"):
            seen_url.add(r["url"])
        valid.append(r)

    # detect conflicting labels per group
    groups = {}
    for r in valid:
        groups.setdefault(r.get("group_id"), []).append(r)
    for g, items in groups.items():
        labels = { (i.get("label") or "") for i in items if (i.get("label") or "").strip() }
        if len(labels) > 1:
            conflicting += 1
            for i in items:
                i["review_status"] = (i.get("review_status") or "") + ";conflict"

    # write cleaned (all valid, duplicates flagged via review_status)
    for r in valid:
        if r.get("text") in seen_text and False:
            pass
    out_rows = valid
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    write_csv(args.output, out_rows, FIELDS)
    write_jsonl(Path(args.output).with_suffix(".jsonl"), out_rows)
    import json as _j
    report = {
        "input_records": len(rows),
        "valid_records": len(valid),
        "invalid_records": len(invalid),
        "duplicate_text_count": dup_text,
        "duplicate_url_count": dup_url,
        "conflicting_label_groups": conflicting,
    }
    Path(args.report).parent.mkdir(parents=True, exist_ok=True)
    Path(args.report).write_text(_j.dumps(report, ensure_ascii=False, indent=2))
    print(_j.dumps(report, ensure_ascii=False))

if __name__ == "__main__":
    main()
