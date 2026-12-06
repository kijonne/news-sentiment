"""Stage 20 (Phase 2) — кандидаты в новые positive (честный пул).

Корпус проекта (2172 неиспользованных) исчерпан по чистому positive:
доминируют выборы/заявления/негатив. Найдено 7 кандидатов (4 solid,
3 needs_context). 1383 исключён как дубль события (v2 id 1317).
Метки НЕ присваиваются.
"""

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data/processed"

# id -> (quality, topic, reason)
CURATED = {
    "1118": ("solid", "происшествия",
             "Ребёнок выжил после падения — положительный исход (выживание)"),
    "1143": ("solid", "экономика",
             "Возобновление работы нефтепровода после сбоя — восстановление"),
    "2074": ("solid", "экономика",
             "Возобновление поставок газа после ремонта — восстановление"),
    "1677": ("solid", "происшествия",
             "Успешная эвакуация альпинистов — спасение/положительный исход"),
    "274": ("needs_context", "происшествия",
            "Военный успех (освобождение н.п.) — зависит от перспективы"),
    "2077": ("needs_context", "происшествия",
             "Военный успех (освобождение территории) — зависит от перспективы"),
    "2301": ("needs_context", "происшествия",
             "Военный успех (разгром системы защиты) — зависит от перспективы"),
}


def main():
    manual = {r["article_id"]: r for r in csv.DictReader(open(PROC / "manual_labeling.csv", encoding="utf-8"))}
    merged = {r["article_id"]: r for r in csv.DictReader(open(ROOT / "data/interim/merged.csv", encoding="utf-8"))}
    v2ids = {r["article_id"] for r in csv.DictReader(open(PROC / "moodnews_manual_dataset_v2.csv", encoding="utf-8"))}

    cols = ["article_id", "title", "available_text", "text_source", "source",
            "published_at", "topic", "url", "candidate_reason", "candidate_quality",
            "human_final_label", "human_comment", "review_status"]
    rows = []
    for aid, (q, topic, reason) in CURATED.items():
        assert aid not in v2ids, f"{aid} уже в v2"
        r = manual[aid]
        m = merged.get(aid, {})
        text = (r.get("available_text") or "").strip() or r["title"]
        text_source = "full_text" if (m.get("title_only") == "False") else "title_only"
        rows.append({
            "article_id": aid, "title": r["title"], "available_text": text,
            "text_source": text_source, "source": m.get("source", ""),
            "published_at": m.get("published_at", ""), "topic": topic,
            "url": m.get("url", ""), "candidate_reason": reason,
            "candidate_quality": q,
            "human_final_label": "", "human_comment": "", "review_status": "pending",
        })

    with open(PROC / "stage20_positive_candidates.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)

    from collections import Counter
    print("Кандидатов:", len(rows))
    print("quality:", dict(Counter(r["candidate_quality"] for r in rows)))
    print("text_source:", dict(Counter(r["text_source"] for r in rows)))


if __name__ == "__main__":
    main()