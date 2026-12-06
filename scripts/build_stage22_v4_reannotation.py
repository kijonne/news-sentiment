"""Stage 22 — выгрузка независимого test для ручной переразметки по v4.

Выход: data/processed/stage22_test_v4_reannotation.csv
- 90 валидных записей (пустая строка 91 исключена).
- Текущие метки НЕ изменяются; они даются только как справка (current_label_pre_v4).
- Поля v4_label / v4_needs_context / v4_comment — пустые, для заполнения человеком.
- label_origin фиксируется как v4_recheck при последующей интеграции.
"""

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data/processed"
CLASSES = ("positive", "negative", "neutral")


def main():
    src = list(csv.DictReader(open(PROC / "stage20_independent_test.csv", encoding="utf-8")))
    valid = [r for r in src
             if r["title"].strip() and r["text"].strip()
             and r["manual_label"] in CLASSES]

    cols = ["article_id", "title", "text", "text_source", "source", "published_at",
            "topic", "url", "current_label_pre_v4", "v4_label",
            "v4_needs_context", "v4_comment"]
    out = []
    for r in valid:
        out.append({
            "article_id": r["article_id"], "title": r["title"], "text": r["text"],
            "text_source": r.get("text_source", ""), "source": r.get("source", ""),
            "published_at": r.get("published_at", ""), "topic": r.get("topic", ""),
            "url": r.get("url", ""),
            "current_label_pre_v4": r["manual_label"],
            "v4_label": "", "v4_needs_context": "", "v4_comment": "",
        })

    with open(PROC / "stage22_test_v4_reannotation.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(out)

    from collections import Counter
    print("Исходный test:", len(src), "| валидных:", len(valid), "| пустых исключено:", len(src) - len(valid))
    print("Распределение current (pre-v4):", dict(Counter(r["current_label_pre_v4"] for r in out)))
    print("v4_label пуст у всех:", all(r["v4_label"] == "" for r in out))
    print("Файл:", PROC / "stage22_test_v4_reannotation.csv")


if __name__ == "__main__":
    main()