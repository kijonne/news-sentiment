"""Stage 19/20 — сборка moodnews_manual_dataset_v2.csv из v1 + решений человека.

Правила приоритета меток:
  1. human_final_label (из positive_review / adjudicated_review / candidates) -> label_origin=human_rechecked
  2. иначе manual_label из v1 -> label_origin как в v1 (first_annotator / adjudicated)
Исключаются uncertain / needs_context / unresolved / пустые.
Новые кандидаты добавляются с origin_set=stage19_new.
v1 НЕ изменяется.
"""

import csv
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data/processed"

VALID = {"positive", "negative", "neutral"}


def is_degenerate(t):
    t = (t or "").strip()
    if not t:
        return True
    if re.fullmatch(r"<p>[^<]+</p>", t):
        return True
    if len(re.sub(r"<[^>]+>", "", t).strip()) < 15:
        return True
    return False


def load(p):
    return list(csv.DictReader(open(p, encoding="utf-8")))


def main():
    v1 = load(PROC / "moodnews_manual_dataset_v1.csv")
    pos_rev = {r["article_id"]: r for r in load(PROC / "stage19_positive_review.csv")}
    adj_rev = {r["article_id"]: r for r in load(PROC / "stage19_adjudicated_review.csv")}
    cand = load(PROC / "stage19_positive_candidates.csv")

    # Контроль согласованности пересечений 1776/366
    for aid in set(pos_rev) & set(adj_rev):
        p = pos_rev[aid]["human_final_label"].strip()
        a = adj_rev[aid]["human_final_label"].strip()
        assert p == a, f"конфликт {aid}: {p} vs {a}"

    human = {}
    human.update({aid: r["human_final_label"].strip() for aid, r in pos_rev.items()})
    human.update({aid: r["human_final_label"].strip() for aid, r in adj_rev.items()})

    out = []
    excluded = []
    fixed_degenerate = 0
    for r in v1:
        aid = r["article_id"]
        lab = human.get(aid, r["manual_label"]).strip()
        origin = "human_rechecked" if aid in human else r["label_origin"]
        if lab not in VALID:
            excluded.append((aid, lab, r["title"]))
            continue
        raw = r["text"] if r["text"].strip() else ""
        if is_degenerate(raw):
            text = r["title"]
            fixed_degenerate += 1
        else:
            text = raw
        out.append({
            "article_id": aid, "url": r["url"], "title": r["title"],
            "text": text,
            "available_text": text,
            "text_source": r["text_source"], "source": r["source"],
            "published_at": r["published_at"], "topic": r["topic"],
            "manual_label": lab, "origin_set": r["origin_set"],
            "label_origin": origin, "group_id": r["group_id"],
            "review_status": "reviewed" if aid in human else "not_required",
        })

    # Новые кандидаты
    for r in cand:
        lab = r["human_final_label"].strip()
        if lab not in VALID:
            excluded.append((r["article_id"], lab, r["title"]))
            continue
        raw = r["available_text"].strip()
        if is_degenerate(raw):
            text = r["title"]
            fixed_degenerate += 1
        else:
            text = raw
        out.append({
            "article_id": r["article_id"], "url": "", "title": r["title"],
            "text": text, "available_text": text,
            "text_source": r["text_source"], "source": r["source"],
            "published_at": r["published_at"], "topic": r["topic"],
            "manual_label": lab, "origin_set": "stage19_new",
            "label_origin": "human_rechecked", "group_id": "",
            "review_status": "reviewed",
        })

    cols = ["article_id", "url", "title", "text", "available_text", "text_source",
            "source", "published_at", "topic", "manual_label", "origin_set",
            "label_origin", "group_id", "review_status"]
    with open(PROC / "moodnews_manual_dataset_v2.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(out)

    print("v2 записей:", len(out))
    print("распределение:", dict(Counter(r["manual_label"] for r in out)))
    print("label_origin:", dict(Counter(r["label_origin"] for r in out)))
    print("origin_set:", dict(Counter(r["origin_set"] for r in out)))
    print("исправлено вырожденных текстов:", fixed_degenerate)
    print("исключено:", excluded)
    # уникальность
    print("уник. article_id:", len({r['article_id'] for r in out}),
          "| уник. text:", len({r['text'].strip() for r in out}))


if __name__ == "__main__":
    main()