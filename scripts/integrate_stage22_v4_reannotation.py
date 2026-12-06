"""Stage 22 — проверка и интеграция v4-переразметки test (после заполнения человеком).

Вход:  data/processed/stage22_test_v4_reannotation.csv (заполненный v4_label).
Выход: data/processed/stage22_test_v4_labeled.csv  (НОВЫЙ файл, исходный test не трогается)
       data/reports/stage22_v4_reannotation_changes.csv (список изменений меток)
       data/reports/stage22_v4_reannotation_summary.json

Правила:
- v4_label должен быть positive/negative/neutral у всех 90; иначе — отчёт о незаполненных.
- Ничего не объединяется автоматически; только фиксация новой версии теста.
"""

import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data/processed"
REP = ROOT / "data/reports"
CLASSES = ("positive", "negative", "neutral")

SRC = PROC / "stage22_test_v4_reannotation.csv"
OUT = PROC / "stage22_test_v4_labeled.csv"
CHG = REP / "stage22_v4_reannotation_changes.csv"
SUM = REP / "stage22_v4_reannotation_summary.json"


def main():
    rows = list(csv.DictReader(open(SRC, encoding="utf-8")))
    cols = list(rows[0].keys())

    missing = [r["article_id"] for r in rows if r["v4_label"].strip() not in CLASSES]
    if missing:
        print(f"НЕЗАПОЛНЕННЫЕ/НЕКОРРЕКТНЫЕ v4_label: {len(missing)} -> {missing}")
        print("Заполните v4_label (positive/negative/neutral) и запустите снова.")
        return

    changes = []
    for r in rows:
        if r["v4_label"].strip() != r["current_label_pre_v4"].strip():
            changes.append({
                "article_id": r["article_id"], "title": r["title"],
                "current_label_pre_v4": r["current_label_pre_v4"],
                "v4_label": r["v4_label"].strip(),
                "v4_needs_context": r["v4_needs_context"],
                "v4_comment": r["v4_comment"],
            })

    # новый файл теста с v4-метками + label_origin
    out_cols = ["article_id", "title", "text", "text_source", "source", "published_at",
                "topic", "url", "manual_label", "label_origin", "group_id"]
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=out_cols)
        w.writeheader()
        for r in rows:
            w.writerow({
                "article_id": r["article_id"], "title": r["title"], "text": r["text"],
                "text_source": r["text_source"], "source": r["source"],
                "published_at": r["published_at"], "topic": r["topic"], "url": r["url"],
                "manual_label": r["v4_label"].strip(),
                "label_origin": "v4_recheck",
                "group_id": r.get("group_id", ""),
            })

    with open(CHG, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(changes[0].keys()) if changes else
                           ["article_id", "title", "current_label_pre_v4", "v4_label",
                            "v4_needs_context", "v4_comment"])
        w.writeheader()
        w.writerows(changes)

    summary = {
        "n_total": len(rows),
        "n_filled": len(rows),
        "n_changes": len(changes),
        "current_dist_pre_v4": dict(Counter(r["current_label_pre_v4"] for r in rows)),
        "v4_dist": dict(Counter(r["v4_label"].strip() for r in rows)),
        "changes_by_transition": dict(Counter(
            f"{r['current_label_pre_v4']}->{r['v4_label'].strip()}" for r in changes)),
        "needs_context": [r["article_id"] for r in rows if r["v4_needs_context"].strip()],
        "out_test": str(OUT.relative_to(ROOT)),
        "changes_file": str(CHG.relative_to(ROOT)),
    }
    SUM.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    print("Заполнено:", len(rows), "| изменений меток:", len(changes))
    print("Распределение v4:", summary["v4_dist"])
    print("Переходы:", summary["changes_by_transition"])
    print("needs_context:", summary["needs_context"])
    print("Новый тест:", OUT.relative_to(ROOT))
    print("Список изменений:", CHG.relative_to(ROOT))


if __name__ == "__main__":
    main()