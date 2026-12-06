"""Stage 23.7 — подготовка слепого файла ручной v4-разметки independent test (90).

Слепой: НЕ включает исходные human-метки, AI-v4 метки, предсказания, старые комментарии.
Поля manual_v4_label и annotator_comment — пустые. review_status=pending_human_review.
Контекст: full_text из test, либо восстановленный из raw (по article_id), иначе needs_context.
Исходный test не изменяется.
"""

import csv
import html
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data/processed"

COLS = ["article_id", "title", "available_context", "source", "published_at",
        "manual_v4_label", "annotator_comment", "context_status", "review_status"]

# Минимальная длина очищенного текста, чтобы считать raw-восстановление полным контекстом
# (короткие HTML-подписи к фото <60 симв. не являются контекстом).
MIN_BODY_LEN = 100


def load(p):
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def clean(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()


def main():
    test = load(PROC / "stage20_independent_test.csv")
    raw = {r["article_id"]: r for r in load(PROC.parent / "raw/moodnews_export.csv")}

    rows = []
    for r in test:
        aid = r["article_id"].strip()
        if not (aid and r["title"].strip() and r["text"].strip() and r["manual_label"].strip()):
            continue  # пропускаем пустую строку 91
        title = r["title"].strip()
        if r["text_source"] == "full_text":
            ctx, status = clean(r["text"]), "full_text"
        else:
            rr = raw.get(aid, {})
            body = clean(rr.get("content") or rr.get("summary") or "")
            if len(body) >= MIN_BODY_LEN and body != title:
                ctx, status = body, "recovered_from_raw"
            else:
                ctx, status = title, "needs_context"
        rows.append({
            "article_id": aid, "title": title, "available_context": ctx,
            "source": r.get("source", ""), "published_at": r.get("published_at", ""),
            "manual_v4_label": "", "annotator_comment": "",
            "context_status": status, "review_status": "pending_human_review",
        })

    out = PROC / "stage23_7_human_test_relabeling.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(rows)

    from collections import Counter
    print("rows:", len(rows))
    print("unique article_id:", len(set(r["article_id"] for r in rows)))
    print("context_status:", dict(Counter(r["context_status"] for r in rows)))
    print("labels empty:", all(r["manual_v4_label"] == "" for r in rows))
    print("comments empty:", all(r["annotator_comment"] == "" for r in rows))
    print("all pending:", all(r["review_status"] == "pending_human_review" for r in rows))
    print("out:", out.relative_to(ROOT))
    print("\nrecovered_from_raw:")
    for r in rows:
        if r["context_status"] == "recovered_from_raw":
            print(f"  {r['article_id']}: {r['available_context'][:90]}")


if __name__ == "__main__":
    main()