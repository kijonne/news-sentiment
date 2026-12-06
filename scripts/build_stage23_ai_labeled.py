"""Stage 23.1.2-C — диагностический тест с AI-предразметкой (v4_ai_recheck).

Источник AI-меток: data/processed/stage23_test_relabeling_annotator.csv
База (исходные поля): data/processed/stage20_independent_test.csv
Выход: data/processed/stage23_test_v4_ai_labeled.csv (90 валидных, битая строка исключена).

Метки — AI, НЕ human/gold. label_origin=v4_ai_recheck. Исходные метки не меняются.
"""

import csv
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data/processed"

ORIG = PROC / "stage20_independent_test.csv"
ANNOT = PROC / "stage23_test_relabeling_annotator.csv"
OUT = PROC / "stage23_test_v4_ai_labeled.csv"

VALID = {"positive", "negative", "neutral"}
OUT_COLS = ["article_id", "title", "text", "text_source", "source", "published_at",
            "topic", "url", "group_id", "manual_label", "previous_manual_label",
            "v4_manual_label", "label_origin", "review_status"]


def main():
    orig = list(csv.DictReader(open(ORIG, encoding="utf-8")))
    ai = {r["article_id"]: r["v4_manual_label"].strip()
          for r in csv.DictReader(open(ANNOT, encoding="utf-8"))}

    rows, skipped_blank = [], 0
    for r in orig:
        aid = r["article_id"]
        if aid == "":            # полностью исключаем битую строку
            skipped_blank += 1
            continue
        label = ai.get(aid, "")
        assert label in VALID, f"bad AI label for {aid}: {label!r}"
        rows.append({
            "article_id": aid, "title": r["title"], "text": r["text"],
            "text_source": r.get("text_source", ""), "source": r.get("source", ""),
            "published_at": r.get("published_at", ""), "topic": r.get("topic", ""),
            "url": r.get("url", ""), "group_id": r.get("group_id", ""),
            "manual_label": r["manual_label"],               # исходная метка — не меняется
            "previous_manual_label": r["manual_label"],       # копия исходной
            "v4_manual_label": label,                          # AI-метка
            "label_origin": "v4_ai_recheck",
            "review_status": "ai_recheck_diagnostic",
        })

    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=OUT_COLS)
        w.writeheader()
        w.writerows(rows)

    # ---- checks ----
    print("=== CHECKS ===")
    print("rows:", len(rows), "| skipped blank:", skipped_blank)
    print("unique non-empty article_id:", len({r['article_id'] for r in rows}) == len(rows) and all(r['article_id'] for r in rows))
    print("all v4 valid:", all(r['v4_manual_label'] in VALID for r in rows))
    print("0 empty v4:", all(r['v4_manual_label'].strip() for r in rows))
    print("0 duplicates:", len({r['article_id'] for r in rows}) == len(rows))
    orig_valid = {r['article_id'] for r in orig if r['article_id'] != ''}
    print("90/90 match orig Stage21 test:", {r['article_id'] for r in rows} == orig_valid)
    print("blank row absent:", all(r['article_id'] != '' for r in rows))
    print("label_origin all v4_ai_recheck:", all(r['label_origin'] == 'v4_ai_recheck' for r in rows))
    print("manual_label unchanged vs orig:",
          all(r['manual_label'] == next(o['manual_label'] for o in orig if o['article_id'] == r['article_id']) for r in rows))
    print("\nv4 dist:", dict(Counter(r['v4_manual_label'] for r in rows)))
    print("orig dist (90 valid):", dict(Counter(r['manual_label'] for r in rows)))
    print("out:", OUT.relative_to(ROOT))


if __name__ == "__main__":
    main()