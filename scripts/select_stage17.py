"""Stage 17 — подготовка слепой выборки для 2-го аннотатора (100 статей).

50 из Stage 12 + 50 из Stage 15, стратификация по классам, разные темы/источники,
без дублей заголовков и повторяющихся событий (group_id).

Выход: data/processed/stage17_second_annotator.csv — БЕЗ первой разметки и любых
подсказок (только article_id, title, available_text, text_source, поля 2-го аннотатора).
"""

import csv
import json
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

SEED = 42
ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data/processed"
REP = ROOT / "data/reports"


def load(p):
    with open(ROOT / p, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def norm(t):
    t = (t or "").lower().strip()
    t = re.sub(r"\d{1,2}:\d{2}\s*$", "", t)
    t = re.sub(r"[^\w\s]", " ", t, flags=re.UNICODE)
    return re.sub(r"\s+", " ", t).strip()


def is_degenerate_fulltext(text):
    """True, если полный текст — failed extraction (напр. '<p>Имя Фамилия</p>')."""
    t = (text or "").strip()
    if len(t) < 60:
        return True
    if re.fullmatch(r"<p>[^<]+</p>", t):
        return True
    return False


def interleave_by_topic(rows, rng):
    """Жадный отбор: на каждом шаге берём кандидата, чьи источник и тема
    представлены меньше всего (балансирует обе маргиналии)."""
    remaining = list(rows)
    rng.shuffle(remaining)
    src_cnt = Counter()
    top_cnt = Counter()
    out = []
    while remaining:
        best = None
        best_key = None
        for r in remaining:
            key = (
                max(src_cnt[r["source"]], top_cnt[r["topic"]]),
                src_cnt[r["source"]] + top_cnt[r["topic"]],
                rng.random(),
            )
            if best_key is None or key < best_key:
                best_key = key
                best = r
        out.append(best)
        remaining.remove(best)
        src_cnt[best["source"]] += 1
        top_cnt[best["topic"]] += 1
    return out


def select(rows, quota, used_titles, used_groups, rng):
    """quota: dict class->count. Возвращает выбранные строки."""
    picked = []
    by_class = defaultdict(list)
    for r in rows:
        by_class[r["manual_label"]].append(r)
    for cls, n in quota.items():
        cands = interleave_by_topic(by_class[cls], rng)
        cnt = 0
        for r in cands:
            if cnt >= n:
                break
            nt = norm(r["title"])
            gid = r["group_id"] or ("id:" + r["article_id"])
            if nt in used_titles or gid in used_groups:
                continue
            used_titles.add(nt)
            used_groups.add(gid)
            picked.append(r)
            cnt += 1
        if cnt < n:
            print(f"  WARN: {cls} quota {n}, picked only {cnt}")
    return picked


def main():
    rng = random.Random(SEED)
    s12 = load("data/processed/stage12_manual_labeling.csv")
    s15 = load("data/processed/stage15_manual_labeling.csv")
    merged = {r["article_id"]: r for r in load("data/interim/merged.csv")}

    for r in s12 + s15:
        m = merged.get(r["article_id"], {})
        r["group_id"] = m.get("group_id", "")

    used_titles, used_groups = set(), set()
    # Отбрасываем full_text с вырожденным текстом (сбой извлечения) в обоих наборах
    deg = 0
    for rows in (s12, s15):
        keep = []
        for r in rows:
            if r["text_source"] == "full_text" and is_degenerate_fulltext(r["text"]):
                deg += 1
                continue
            keep.append(r)
        rows[:] = keep
    print(f"degenerate full_text excluded: {deg}")
    # Stage 12: 50 (13/14/23)
    q12 = {"positive": 13, "negative": 14, "neutral": 23}
    p12 = select(s12, q12, used_titles, used_groups, rng)
    # Stage 15: 50 (8/27/15)
    q15 = {"positive": 8, "negative": 27, "neutral": 15}
    p15 = select(s15, q15, used_titles, used_groups, rng)

    selected = p12 + p15
    assert len(selected) == 100, f"selected {len(selected)}"
    assert len({r["article_id"] for r in selected}) == 100
    assert len({norm(r["title"]) for r in selected}) == 100

    out_cols = ["article_id", "title", "available_text", "text_source",
                "second_manual_label", "second_manual_needs_context", "annotator_comment"]
    with open(PROC / "stage17_second_annotator.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=out_cols)
        w.writeheader()
        for r in selected:
            w.writerow({
                "article_id": r["article_id"],
                "title": r["title"],
                "available_text": r["text"],   # реальное содержимое (заголовок или полный текст)
                "text_source": r["text_source"],
                "second_manual_label": "",
                "second_manual_needs_context": "",
                "annotator_comment": "",
            })

    # статистика (не содержит меток 1-го аннотатора в выходном файле)
    def dist(rows, key):
        return dict(Counter(r[key] for r in rows))

    stats = {
        "seed": SEED,
        "n_total": len(selected),
        "n_stage12": len(p12),
        "n_stage15": len(p15),
        "by_source": dist(selected, "source"),
        "by_topic": dist(selected, "topic"),
        "by_text_source": dist(selected, "text_source"),
        "by_set": {"stage12": len(p12), "stage15": len(p15)},
        "class_dist_stage12": dict(Counter(r["manual_label"] for r in p12)),
        "class_dist_stage15": dict(Counter(r["manual_label"] for r in p15)),
        "unique_groups": len({r["group_id"] for r in selected if r["group_id"]}),
        "note": "class_dist_* — только для внутренней проверки; в выходной файл метки не попадают",
    }
    (REP / "stage17_selection_stats.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()