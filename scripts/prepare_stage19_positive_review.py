"""Stage 19 (Phase 2) — подготовка файла перепроверки 103 positive.

Включает все 103 positive из v1. 73 (requires_human_review=true) → review_status=pending,
30 → not_required. human_final_label/human_comment пусты. Метки и рекомендации Stage 18 сохранены.
"""

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data/processed"
REP = ROOT / "data/reports"


def load(p):
    with open(ROOT / p, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main():
    v1 = {r["article_id"]: r for r in load("data/processed/moodnews_manual_dataset_v1.csv")}
    audit = {r["article_id"]: r for r in load("data/reports/stage18_positive_audit.csv")}
    pos_ids = [aid for aid, r in v1.items() if r["manual_label"] == "positive"]
    assert len(pos_ids) == 103, len(pos_ids)
    assert set(pos_ids) == set(audit), "audit ids != positive ids"

    cols = ["article_id", "title", "available_text", "text_source", "current_label",
            "audit_suggestion", "audit_comment", "requires_human_review",
            "human_final_label", "human_comment", "review_status"]
    rows = []
    for aid in pos_ids:
        v = v1[aid]
        a = audit[aid]
        review = a["requires_human_review"].strip().lower() == "true"
        rows.append({
            "article_id": aid,
            "title": v["title"],
            "available_text": v["text"],
            "text_source": v["text_source"],
            "current_label": "positive",
            "audit_suggestion": a["audit_suggestion"],
            "audit_comment": a["audit_comment"],
            "requires_human_review": "true" if review else "false",
            "human_final_label": "",
            "human_comment": "",
            "review_status": "pending" if review else "not_required",
        })

    with open(PROC / "stage19_positive_review.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)

    from collections import Counter
    print("rows:", len(rows))
    print("review_status:", dict(Counter(r["review_status"] for r in rows)))
    print("human_final_label empty:", all(r["human_final_label"] == "" for r in rows))
    print("audit_suggestion preserved:", dict(Counter(r["audit_suggestion"] for r in rows)))


if __name__ == "__main__":
    main()