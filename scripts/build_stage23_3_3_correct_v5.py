"""Stage 23.3.3 — controlled v4 label correction -> Dataset v5.

Меняются ТОЛЬКО подтверждённые человеком метки (4 записи: 1573, 2772, 1131, 749 -> neutral).
v4 НЕ перезаписывается (сохраняются исходные значения). История — в отдельном CSV.
2139 остаётся neutral (без авто-выбора). 1515/1982/2245 — без изменений.
"""

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data/processed"

# article_id -> (new_label, reason)
CORRECT = {
    "1573": ("neutral", "Рекламный/extlink-анонс «возможности экономии» без наступившего результата — v4 §0/§11 (было positive)"),
    "2772": ("neutral", "Теракт с 1 погибшим и 4 ранеными + задержания — смешанное событие, доминирует негатив — v4 §9 (было positive)"),
    "1131": ("neutral", "Волки нападали на собак, прямой угрозы людям нет — смешанное событие — v4 §9 (было positive)"),
    "749":  ("neutral", "Стрельба из страйкбольного пистолета без пострадавших — минорный инцидент без наступившего позитива (было positive)"),
}

APPROVED_BY = "human (рекомендация пользователя 2026-12-06)"
STAGE = "stage23_3_3"
DATE = "2026-12-06"

V4_COLS = ["article_id", "url", "title", "text", "available_text", "text_source",
           "source", "published_at", "topic", "manual_label", "origin_set",
           "label_origin", "group_id", "review_status"]

HIST_COLS = ["article_id", "title", "original_label", "new_label",
             "label_origin_before", "label_origin_after",
             "reason", "stage", "date", "approved_by", "review_status"]


def load(p):
    with open(p, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main():
    v4 = load(PROC / "moodnews_manual_dataset_v4.csv")
    v5, hist = [], []
    for r in v4:
        r = dict(r)
        aid = r["article_id"]
        if aid in CORRECT:
            new_lab, reason = CORRECT[aid]
            hist.append({
                "article_id": aid, "title": r["title"],
                "original_label": r["manual_label"], "new_label": new_lab,
                "label_origin_before": r["label_origin"],
                "label_origin_after": "human_v4_corrected",
                "reason": reason, "stage": STAGE, "date": DATE,
                "approved_by": APPROVED_BY, "review_status": r["review_status"],
            })
            r["manual_label"] = new_lab
            r["label_origin"] = "human_v4_corrected"
        v5.append(r)

    out_v5 = PROC / "moodnews_manual_dataset_v5.csv"
    with open(out_v5, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=V4_COLS)
        w.writeheader()
        w.writerows(v5)

    out_hist = PROC / "stage23_3_3_label_corrections.csv"
    with open(out_hist, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=HIST_COLS)
        w.writeheader()
        w.writerows(hist)

    from collections import Counter
    print("v4 rows:", len(v4), "dist:", dict(Counter(x["manual_label"] for x in v4)))
    print("v5 rows:", len(v5), "dist:", dict(Counter(x["manual_label"] for x in v5)))
    print("corrections:", len(hist), [h["article_id"] for h in hist])
    print("out_v5:", out_v5.relative_to(ROOT))
    print("out_hist:", out_hist.relative_to(ROOT))


if __name__ == "__main__":
    main()