"""Stage 20.4 — AI-заполнение 2-го аннотатора (по title/text, независимо, v4).

Заполняются ТОЛЬКО пустые second_manual_label. Уже заполненные (7) сохраняются.
Метки 1-го аннотатора НЕ используются при простановке.
"""

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data/processed"

# Независимая оценка по title/text (v4): article_id -> label
AI = {
    "1189": "neutral", "1201": "negative", "1210": "neutral", "1275": "neutral",
    "1289": "positive", "1317": "positive", "1350": "neutral", "14": "neutral",
    "1412": "neutral", "1455": "positive", "1458": "neutral", "1530": "positive",
    "1552": "negative", "1576": "neutral", "1587": "negative", "1605": "negative",
    "1611": "negative", "1629": "positive", "1659": "negative", "1689": "neutral",
    "1707": "neutral", "1797": "neutral", "18": "neutral", "1814": "neutral",
    "1824": "positive", "1855": "neutral", "186": "neutral", "188": "negative",
    "1942": "neutral", "1969": "neutral", "1974": "neutral", "2060": "negative",
    "2074": "positive", "2084": "neutral", "2139": "positive", "2160": "positive",
    "2182": "positive", "2285": "negative", "2297": "negative", "2320": "negative",
    "2353": "neutral", "2379": "positive", "24": "neutral", "2425": "positive",
    "2458": "negative", "2492": "negative", "2494": "neutral", "2533": "neutral",
    "2550": "neutral", "260": "neutral", "2602": "positive", "2632": "negative",
    "265": "neutral", "2659": "positive", "268": "positive", "2710": "positive",
    "2727": "positive", "2741": "positive", "2753": "negative", "2765": "negative",
    "301": "negative", "31": "positive", "35": "negative", "358": "positive",
    "383": "neutral", "388": "neutral", "415": "negative", "425": "negative",
    "46": "negative", "466": "neutral", "470": "neutral", "472": "neutral",
    "51": "neutral", "527": "neutral", "556": "negative", "597": "neutral",
    "631": "neutral", "644": "neutral", "649": "neutral", "717": "neutral",
    "759": "neutral", "780": "neutral", "812": "neutral", "840": "neutral",
    "863": "neutral", "907": "negative", "92": "positive", "924": "neutral",
    "932": "neutral", "94": "negative", "942": "neutral", "948": "positive",
    "982": "neutral",
    # 7 уже заполненных пользователем — не трогаем:
    # 1, 1011, 1062, 1093, 1109, 1149, 1170
}


def main():
    p = PROC / "stage20_blind_second_annotator.csv"
    rows = list(csv.DictReader(open(p, encoding="utf-8")))
    cols = list(rows[0].keys())
    filled_now = 0
    kept = 0
    for r in rows:
        if r["second_manual_label"].strip():
            kept += 1
            continue
        aid = r["article_id"]
        if aid in AI:
            r["second_manual_label"] = AI[aid]
            r["second_manual_needs_context"] = ""
            filled_now += 1
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)

    from collections import Counter
    print("Заполнено AI:", filled_now, "| сохранено ранее заполненных:", kept)
    print("Итого filled:", sum(1 for r in rows if r["second_manual_label"].strip()), "/", len(rows))
    print("Распределение 2-го аннотатора:", dict(Counter(r["second_manual_label"] for r in rows)))
    missing = [r["article_id"] for r in rows if not r["second_manual_label"].strip()]
    print("Пустых осталось:", missing)


if __name__ == "__main__":
    main()