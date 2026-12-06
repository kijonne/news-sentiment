"""Stage 20.4 — слепая выборка для 2-го аннотатора (~100).

Пул: Dataset v3 (541) + валидный независимый тест (90, без пустой строки).
Стратификация: по классу (positive/negative/neutral) × источнику, равномерный
разброс по темам/датам. Метки 1-го аннотатора НЕ включаются. seed 42.
"""

import csv
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data/processed"
SEED = 42

# целевые квоты по классам (≈100)
QUOTA = {"positive": 25, "negative": 35, "neutral": 40}


def load(p):
    return list(csv.DictReader(open(p, encoding="utf-8")))


def norm(t):
    t = re.sub(r"[^\w\s]", " ", (t or "").lower(), flags=re.UNICODE)
    return " ".join(t.split())


def valid_record(r):
    return bool(r.get("title", "").strip()) and bool(r.get("text", "").strip())


def main():
    v3 = load(PROC / "moodnews_manual_dataset_v3.csv")
    test = load(PROC / "stage20_independent_test.csv")

    # объединяем пул с меткой 1-го аннотатора (manual_label)
    pool = []
    for r in v3:
        pool.append({"article_id": r["article_id"], "title": r["title"], "text": r["text"],
                     "text_source": r["text_source"], "source": r["source"],
                     "published_at": r["published_at"], "topic": r["topic"],
                     "url": r["url"], "group_id": r.get("group_id", ""),
                     "label": r["manual_label"]})
    skipped_blank = 0
    for r in test:
        if not valid_record(r) or r["manual_label"] not in ("positive", "negative", "neutral"):
            skipped_blank += 1
            continue
        pool.append({"article_id": r["article_id"], "title": r["title"], "text": r["text"],
                     "text_source": r["text_source"], "source": r["source"],
                     "published_at": r["published_at"], "topic": r["topic"],
                     "url": r["url"], "group_id": r.get("group_id", ""),
                     "label": r["manual_label"]})

    print("Пул (v3 + валидный тест):", len(pool), "| пропущено пустых строк теста:", skipped_blank)

    # дедуп по group_id и норм. title/text
    seen_g, seen_t, seen_x = set(), set(), set()
    dedup = []
    for r in pool:
        nt = norm(r["title"])
        if nt in seen_t or r["text"].strip() in seen_x:
            continue
        g = r["group_id"].strip()
        if g and g in seen_g:
            continue
        dedup.append(r)
        seen_t.add(nt)
        seen_x.add(r["text"].strip())
        if g:
            seen_g.add(g)
    print("После дедупа:", len(dedup))

    # стратификация класс × источник
    by_class = defaultdict(list)
    for r in dedup:
        by_class[r["label"]].append(r)

    selected = []
    for cls, quota in QUOTA.items():
        lst = by_class.get(cls, [])
        if not lst:
            continue
        n = min(quota, len(lst))
        by_src = defaultdict(list)
        for r in lst:
            by_src[r["source"]].append(r)
        # пропорционально источникам
        tot = len(lst)
        alloc = {s: max(1, round(n * len(v) / tot)) for s, v in by_src.items()}
        # стабилизация суммы
        while sum(alloc.values()) > n:
            s = max(alloc, key=lambda k: alloc[k])
            if alloc[s] <= 1:
                break
            alloc[s] -= 1
        while sum(alloc.values()) < n:
            s = max(by_src, key=lambda k: len(by_src[k]) - alloc[k])
            alloc[s] += 1
        for s, sub in by_src.items():
            sub.sort(key=lambda x: (x["topic"], x["published_at"], x["article_id"]))
            k = len(sub)
            m = min(alloc[s], k)
            if m >= k:
                picked = sub
            else:
                idxs = [round(i * (k - 1) / (m - 1)) for i in range(m)] if m > 1 else [0]
                picked = [sub[i] for i in sorted(set(idxs))]
            selected.extend(picked)

    # финальный детерминированный порядок, усечение до ~100
    selected.sort(key=lambda x: x["article_id"])
    if len(selected) > 100:
        selected = selected[:100]

    cols = ["article_id", "title", "text", "text_source", "source", "published_at",
            "topic", "url", "second_manual_label", "second_manual_needs_context",
            "annotator_comment"]
    rows = []
    for r in selected:
        rows.append({
            "article_id": r["article_id"], "title": r["title"], "text": r["text"],
            "text_source": r["text_source"], "source": r["source"],
            "published_at": r["published_at"], "topic": r["topic"], "url": r["url"],
            "second_manual_label": "", "second_manual_needs_context": "",
            "annotator_comment": "",
        })

    with open(PROC / "stage20_blind_second_annotator.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)

    print("\nВыбрано:", len(rows))
    # распределение по классам (по внутреннему пулу, НЕ в файле)
    print("По классам (служ.):", dict(Counter(r["label"] for r in selected)))
    print("По источникам:", dict(Counter(r["source"] for r in rows)))
    print("По темам:", dict(Counter(r["topic"] for r in rows)))
    print("По text_source:", dict(Counter(r["text_source"] for r in rows)))
    print("second_manual_label пуст:", all(r["second_manual_label"] == "" for r in rows))
    print("нет меток 1-го аннотатора в файле:", "manual_label" not in cols and "label" not in cols)


if __name__ == "__main__":
    main()