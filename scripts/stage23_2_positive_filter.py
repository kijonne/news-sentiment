"""Stage 23.2.1 — черновой фильтр positive-кандидатов по v4 (только поиск, не метки).

Пул: raw − v3 − test. Ключевые слова v4-positive (реализованные последствия).
Вывод для ручного разбора: article_id, title, text_source, group_id, score, hits.
"""

import csv
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data/processed"


def load(p):
    with open(p, encoding="utf-8") as f:
        return list(csv.DictReader(f))


# v4-positive: реализованные позитивные последствия
STRONG = [
    r"выиграл\w*\s+(?:чемпион|золото|кубок|турнир|финал|матч|сражени|бронзу|серебро)",
    r"стала?\s+чемпион", r"чемпион\w*\s+(?:мира|европы|страны|россии)",
    r"спас\w*\s+\w+", r"спасен", r"спасение", r"нашли\s+жив\w*", r"выжил\w*",
    r"не\s+пострадал", r"снял\w*\s+санкции", r"отмен\w*\s+санкции",
    r"исключ\w*\s+из\s+санкцион", r"вылеч\w*", r"выздоровел", r"лечение\s+\w+",
    r"вакцин\w*\s+\w+", r"ученые\s+нашли", r"открыл\w*\s+лекарств",
    r"зарплат\w*\s+выросл", r"подешевел", r"снижени\w*\s+цен", r"рубль\s+укрепил",
    r"индекс\s+\w*\s*выросл", r"доход\w*\s+выросл", r"построил\w*\s+\w+",
    r"завершил\w*\s+\w+", r"реновац\w*\s+заверш", r"запустил\w*\s+\w+",
    r"приговор\w*\s+\w+", r"задержал\w*\s+\w+", r"поймал\w*\s+\w+",
    r"ликвидир\w*\s+\w+", r"вернул\w*\s+\w+", r"восстановил\w*\s+\w+",
]
WEAK = [r"побед", r"успех", r"рекорд", r"впервые", r"лучш", r"рост", r"улучшени", r"помог"]


def main():
    raw = load(PROC.parent / "raw/moodnews_export.csv")
    v3 = load(PROC / "moodnews_manual_dataset_v3.csv")
    test = load(PROC / "stage20_independent_test.csv")
    merged = {r["article_id"]: r for r in load(PROC.parent / "interim/merged.csv")}

    used = {r["article_id"] for r in v3} | {r["article_id"] for r in test if r["article_id"]}
    pool = [r for r in raw if r["article_id"] not in used]

    pat_s = [re.compile(p, re.I) for p in STRONG]
    pat_w = [re.compile(p, re.I) for p in WEAK]

    cands = []
    for r in pool:
        title = r["title"]
        body = (r.get("content") or "") + " " + (r.get("summary") or "")
        text = title + " " + body
        hits_s = [p.pattern for p in pat_s if p.search(text)]
        hits_w = [p.pattern for p in pat_w if p.search(text)]
        score = 3 * len(hits_s) + len(hits_w)
        if hits_s or (len(hits_w) >= 2):
            m = merged.get(r["article_id"], {})
            cands.append({
                "article_id": r["article_id"], "title": title,
                "text_source": "full_text" if body.strip() else "title_only",
                "group_id": m.get("group_id", ""),
                "topic": m.get("topic", ""),
                "score": score, "strong": "; ".join(hits_s), "weak": "; ".join(hits_w),
            })

    cands.sort(key=lambda x: (-x["score"], x["article_id"]))
    print("pool:", len(pool), "| candidates:", len(cands))
    from collections import Counter
    print("by text_source:", dict(Counter(c["text_source"] for c in cands)))
    print("\n=== TOP candidates (score>=3) ===")
    for c in cands:
        if c["score"] >= 3:
            print(f"{c['article_id']:>5}|sc={c['score']}|{c['text_source'][:4]}|{c['title'][:70]}")
            if c["strong"]:
                print(f"       STRONG: {c['strong'][:80]}")


if __name__ == "__main__":
    main()