"""Stage 23.1 — подготовка независимого test к повторной ручной разметке по v4.

Создаёт ДВА файла (исходный test НЕ изменяется):
1) data/processed/stage23_test_relabeling.csv — служебная версия (со старыми метками
   и предсказаниями Stage 21) — 91 запись.
2) data/processed/stage23_test_relabeling_annotator.csv — версия для аннотатора
   (БЕЗ старых меток, предсказаний и подсказок Stage 22) — 91 запись.

Все 91 записи исходного test сохраняются (включая 1 пустую/битую строку).
"""

import csv
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data/processed"

ORIG = PROC / "stage20_independent_test.csv"
PRED = PROC / "stage22_test_predictions.csv"
SERVICE = PROC / "stage23_test_relabeling.csv"
ANNOT = PROC / "stage23_test_relabeling_annotator.csv"

SERVICE_COLS = ["article_id", "title", "text", "source", "published_at",
                "previous_manual_label", "stage21_prediction", "stage21_confidence",
                "v4_manual_label", "annotator_comment", "label_origin", "review_status"]
ANNOT_COLS = ["article_id", "title", "text", "source", "published_at",
              "v4_manual_label", "annotator_comment", "label_origin", "review_status"]


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    orig_hash_before = sha256(ORIG)
    rows = list(csv.DictReader(open(ORIG, encoding="utf-8")))
    preds = {r["article_id"]: r for r in csv.DictReader(open(PRED, encoding="utf-8"))}

    service, annot = [], []
    for r in rows:
        aid = r["article_id"]
        is_blank = (not r["title"].strip()) or (not r["text"].strip())
        p = preds.get(aid, {})
        status = "malformed_blank" if is_blank else "pending_v4_relabel"
        service.append({
            "article_id": aid, "title": r["title"], "text": r["text"],
            "source": r.get("source", ""), "published_at": r.get("published_at", ""),
            "previous_manual_label": r["manual_label"],
            "stage21_prediction": p.get("pred_label", ""),
            "stage21_confidence": p.get("confidence", ""),
            "v4_manual_label": "", "annotator_comment": "",
            "label_origin": "v4_recheck", "review_status": status,
        })
        annot.append({
            "article_id": aid, "title": r["title"], "text": r["text"],
            "source": r.get("source", ""), "published_at": r.get("published_at", ""),
            "v4_manual_label": "", "annotator_comment": "",
            "label_origin": "v4_recheck", "review_status": status,
        })

    with open(SERVICE, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=SERVICE_COLS); w.writeheader(); w.writerows(service)
    with open(ANNOT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=ANNOT_COLS); w.writeheader(); w.writerows(annot)

    orig_hash_after = sha256(ORIG)

    # ---- checks ----
    from collections import Counter
    print("=== CHECKS ===")
    print("orig rows:", len(rows), "| service rows:", len(service), "| annot rows:", len(annot))
    print("count match:", len(rows) == len(service) == len(annot))
    print("article_id unique (service):", len({r['article_id'] for r in service}) == len(service))
    print("texts identical to orig:", all(s['text'] == o['text'] and s['title'] == o['title']
                                          for s, o in zip(service, rows)))
    print("v4_manual_label empty (service):", all(r['v4_manual_label'] == '' for r in service))
    print("v4_manual_label empty (annot):", all(r['v4_manual_label'] == '' for r in annot))
    print("annotator_comment empty (both):",
          all(r['annotator_comment'] == '' for r in service) and all(r['annotator_comment'] == '' for r in annot))
    leak = {"previous_manual_label", "stage21_prediction", "stage21_confidence"}
    print("annot cols leak old labels/preds:", leak & set(ANNOT_COLS))
    print("service has old labels+preds:", leak <= set(SERVICE_COLS))
    print("orig test unchanged (sha256):", orig_hash_before == orig_hash_after)
    print("label_origin all v4_recheck:", all(r['label_origin'] == 'v4_recheck' for r in service))
    print("review_status dist:", dict(Counter(r['review_status'] for r in service)))
    print("rows with stage21_prediction:", sum(1 for r in service if r['stage21_prediction']))
    print("\nFiles:\n ", SERVICE.relative_to(ROOT), "\n ", ANNOT.relative_to(ROOT))
    print("orig sha256:", orig_hash_before)


if __name__ == "__main__":
    main()