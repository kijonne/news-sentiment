"""Stage 20.2 — сборка moodnews_manual_dataset_v3.csv.

v3 = v2 (534) + 7 прошедших аудит кандидатов Stage 20 = 541.
Метки человека не изменяются. v1/v2 не перезаписываются.
Новые записи: origin_set=stage20_new, label_origin=human_rechecked.
"""

import csv
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data/processed"

VALID = {"positive", "negative", "neutral"}


def load(p):
    return list(csv.DictReader(open(p, encoding="utf-8")))


def is_degenerate(t):
    t = (t or "").strip()
    if not t:
        return True
    if re.fullmatch(r"<p>[^<]+</p>", t):
        return True
    if len(re.sub(r"<[^>]+>", "", t).strip()) < 15:
        return True
    return False


def main():
    v2 = load(PROC / "moodnews_manual_dataset_v2.csv")
    cand = load(PROC / "stage20_positive_candidates.csv")
    merged = {r["article_id"]: r for r in csv.DictReader(open(ROOT / "data/interim/merged.csv", encoding="utf-8"))}

    cols = ["article_id", "url", "title", "text", "available_text", "text_source",
            "source", "published_at", "topic", "manual_label", "origin_set",
            "label_origin", "group_id", "review_status"]

    out = [dict(r) for r in v2]  # копия v2
    v2ids = {r["article_id"] for r in v2}
    v2texts = {r["text"].strip() for r in v2}

    added = []
    skipped = []
    for r in cand:
        aid = r["article_id"]
        lab = r["human_final_label"].strip()
        # только прошедшие аудит: валидная метка + не pending/needs_...
        if lab not in VALID:
            skipped.append((aid, "invalid_label", lab))
            continue
        if aid in v2ids:
            skipped.append((aid, "dup_id_v2", lab))
            continue
        raw = r["available_text"].strip()
        text = r["title"] if is_degenerate(raw) else raw
        if text.strip() in v2texts:
            skipped.append((aid, "dup_text_v2", lab))
            continue
        m = merged.get(aid, {})
        out.append({
            "article_id": aid, "url": m.get("url", ""), "title": r["title"],
            "text": text, "available_text": text,
            "text_source": r["text_source"], "source": r["source"],
            "published_at": r["published_at"], "topic": r["topic"],
            "manual_label": lab, "origin_set": "stage20_new",
            "label_origin": "human_rechecked", "group_id": "",
            "review_status": "reviewed",
        })
        added.append((aid, lab))
        v2ids.add(aid)
        v2texts.add(text.strip())

    with open(PROC / "moodnews_manual_dataset_v3.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(out)

    print("v3 записей:", len(out))
    print("добавлено:", added)
    print("пропущено:", skipped)
    print("распределение:", dict(Counter(r["manual_label"] for r in out)))
    print("label_origin:", dict(Counter(r["label_origin"] for r in out)))
    print("origin_set:", dict(Counter(r["origin_set"] for r in out)))
    print("уник. article_id:", len({r['article_id'] for r in out}),
          "| уник. text:", len({r['text'].strip() for r in out}))


if __name__ == "__main__":
    main()