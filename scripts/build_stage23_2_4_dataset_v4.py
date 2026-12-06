"""Stage 23.2.4 — фиксация статуса ручной v4-разметки + сборка Dataset v4.

- Обновляет review_status -> 'reviewed' в stage23_2_human_review_context.csv
  (метки manual_v4_label и annotator_comment НЕ изменяются).
- Собирает moodnews_manual_dataset_v4.csv = v3 (без изменений) + новые записи.
- Event-dedup: 2201 = тот же event, что v3 2139 -> ИСКЛЮЧЕН (v3 не изменяется).
- v1/v2/v3/тест не перезаписываются.
"""

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data/processed"

# Event-дубли против v3/теста (article_id -> причина). 2201 = v3 2139 (Осин/Беларусь).
EXCLUDE = {"2201": "event-dubl v3 2139 (тот же Осин, задержан в Беларуси 2026-10-18)"}

# Эвристический topic (метаданные, НЕ метка). Нет в raw/merged.
TOPIC = {
    "1573": "экономика",
    "2226": "происшествия",
    "2567": "происшествия",
    "1515": "происшествия",
    "1982": "происшествия",
    "749":  "происшествия",
    "2772": "происшествия",
    "2603": "происшествия",
    "2245": "экология",
    "1131": "экология",
}

V3_COLS = ["article_id", "url", "title", "text", "available_text", "text_source",
           "source", "published_at", "topic", "manual_label", "origin_set",
           "label_origin", "group_id", "review_status"]


def load(p):
    with open(p, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def fix_status():
    """review_status -> reviewed; метки/комментарии не трогаем."""
    p = PROC / "stage23_2_human_review_context.csv"
    rows = load(p)
    cols = list(rows[0].keys())
    for r in rows:
        r["review_status"] = "reviewed"
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    return rows


def build_v4():
    v3 = load(PROC / "moodnews_manual_dataset_v3.csv")
    rev = {r["article_id"]: r for r in load(PROC / "stage23_2_human_review_context.csv")}
    raw = {r["article_id"]: r for r in load(PROC.parent / "raw/moodnews_export.csv")}
    merged = {r["article_id"]: r for r in load(PROC.parent / "interim/merged.csv")}

    new_rows, added = [], []
    for aid, r in rev.items():
        if aid in EXCLUDE:
            continue
        rawr = raw[aid]
        body = (rawr.get("content") or rawr.get("summary") or "").strip()
        text = body if body else rawr["title"]
        tsrc = "full_text" if body else "title_only"
        new_rows.append({
            "article_id": aid,
            "url": rawr.get("url", ""),
            "title": rawr["title"],
            "text": text,
            "available_text": text,
            "text_source": tsrc,
            "source": rawr.get("source", ""),
            "published_at": rawr.get("published_at", ""),
            "topic": TOPIC.get(aid, "прочее/общее"),
            "manual_label": r["manual_v4_label"],
            "origin_set": "stage23_2",
            "label_origin": "human_v4_recheck",
            "group_id": merged.get(aid, {}).get("group_id", ""),
            "review_status": "reviewed",
        })
        added.append((aid, r["manual_v4_label"]))

    out = PROC / "moodnews_manual_dataset_v4.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=V3_COLS)
        w.writeheader()
        w.writerows(v3)        # v3 без изменений
        w.writerows(new_rows)  # добавления

    return v3, added, out


def main():
    rev = fix_status()
    print("review_status updated -> reviewed:", all(r["review_status"] == "reviewed" for r in rev))
    print("labels unchanged (still present):", sum(1 for r in rev if r["manual_v4_label"]))
    print("comments empty:", all(r["annotator_comment"] == "" for r in rev))

    v3, added, out = build_v4()
    from collections import Counter
    print("\nexcluded (event-dubl):", list(EXCLUDE.keys()))
    print("added:", len(added), added)
    print("v3 rows:", len(v3), "| v4 rows:", len(v3) + len(added))
    print("v4 dist:", dict(Counter([x["manual_label"] for x in v3] +
                                   [a[1] for a in added])))
    print("out:", out.relative_to(ROOT))


if __name__ == "__main__":
    main()