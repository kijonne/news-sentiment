"""Stage 17 (Phase 4) — формирование moodnews_manual_dataset_v1.csv.

Подтверждённые записи Stage 12 (300) + Stage 15 (200):
  - если article_id есть в stage17_disagreements.csv (resolved) → manual_label = adjudicated_label;
  - иначе → manual_label = 1-й аннотатор (manual_label).
Деградированный full-text (<p>Имя</p>) заменяется на title (текст становится осмысленным и уникальным).
Сохраняются исходные тексты/источники и информация о происхождении (origin_set, label_origin, group_id).
"""

import csv
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data/processed"
REP = ROOT / "data/reports"
VALID = {"positive", "negative", "neutral"}


def load(p):
    with open(ROOT / p, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def is_degenerate(text):
    t = (text or "").strip()
    return len(t) < 60 or bool(re.fullmatch(r"<p>[^<]+</p>", t))


def main():
    s12 = load("data/processed/stage12_manual_labeling.csv")
    s15 = load("data/processed/stage15_manual_labeling.csv")
    adj = {r["article_id"]: r for r in load("data/processed/stage17_disagreements.csv")}
    merged = {r["article_id"]: r for r in load("data/interim/merged.csv")}

    out_cols = ["article_id", "url", "title", "text", "available_text", "text_source",
                "source", "published_at", "topic", "manual_label",
                "origin_set", "label_origin", "group_id"]

    records = []
    deg_fixed = 0
    for origin, rows in (("stage12", s12), ("stage15", s15)):
        for r in rows:
            aid = r["article_id"]
            if aid in adj and adj[aid]["adjudication_status"].strip() == "resolved":
                label = adj[aid]["adjudicated_label"].strip()
                label_origin = "adjudicated"
            else:
                label = r["manual_label"].strip()
                label_origin = "first_annotator"
            assert label in VALID, (aid, label)

            text = r["text"]
            if r["text_source"] == "full_text" and is_degenerate(text):
                text = r["title"]
                deg_fixed += 1

            records.append({
                "article_id": aid, "url": r["url"], "title": r["title"],
                "text": text, "available_text": r["available_text"],
                "text_source": r["text_source"], "source": r["source"],
                "published_at": r["published_at"], "topic": r["topic"],
                "manual_label": label, "origin_set": origin,
                "label_origin": label_origin,
                "group_id": merged.get(aid, {}).get("group_id", ""),
            })

    # проверки
    assert len(records) == 500, len(records)
    assert len({r["article_id"] for r in records}) == 500
    assert all(r["manual_label"] in VALID for r in records)
    texts = [r["text"].strip() for r in records]
    assert len(set(texts)) == len(texts), "duplicate texts remain"

    with open(PROC / "moodnews_manual_dataset_v1.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=out_cols)
        w.writeheader()
        w.writerows(records)

    def dist(key):
        return dict(Counter(r[key] for r in records))

    stats = {
        "n_total": len(records),
        "degenerate_text_fixed": deg_fixed,
        "by_label": dist("manual_label"),
        "by_origin_set": dist("origin_set"),
        "by_label_origin": dist("label_origin"),
        "by_source": dist("source"),
        "by_topic": dist("topic"),
        "by_text_source": dist("text_source"),
        "unique_texts": len(set(texts)),
        "unique_groups": len({r["group_id"] for r in records if r["group_id"]}),
        "group_ids_multi": {g: c for g, c in Counter(
            r["group_id"] for r in records if r["group_id"]).items() if c > 1},
    }
    (REP / "stage17_dataset_v1_stats.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()