"""Stage 19 (Phase 3) — файл повторной проверки 39 adjudicated-записей.

Сохраняет исходные метки обоих аннотаторов и предыдущее adjudicated-решение.
human_final_label/human_comment пусты, review_status=pending. Подсказок нет.
"""

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data/processed"


def main():
    dis = list(csv.DictReader(open(PROC / "stage17_disagreements.csv", encoding="utf-8")))
    assert len(dis) == 39, len(dis)

    cols = ["article_id", "title", "available_text", "first_manual_label",
            "second_manual_label", "previous_adjudicated_label",
            "human_final_label", "human_comment", "review_status"]
    rows = []
    for r in dis:
        rows.append({
            "article_id": r["article_id"],
            "title": r["title"],
            "available_text": r.get("available_text", ""),
            "first_manual_label": r["first_manual_label"],
            "second_manual_label": r["second_manual_label"],
            "previous_adjudicated_label": r["adjudicated_label"],
            "human_final_label": "",
            "human_comment": "",
            "review_status": "pending",
        })

    with open(PROC / "stage19_adjudicated_review.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)

    from collections import Counter
    print("rows:", len(rows))
    print("review_status:", dict(Counter(r["review_status"] for r in rows)))
    print("human_final_label empty:", all(r["human_final_label"] == "" for r in rows))
    print("prev_adjudicated preserved:", dict(Counter(r["previous_adjudicated_label"] for r in rows)))
    print("first/second preserved (no preferred hint):",
          all(r["first_manual_label"] and r["second_manual_label"] for r in rows))


if __name__ == "__main__":
    main()