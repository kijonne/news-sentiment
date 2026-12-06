"""Stage 18 (Section 4) — категоризация 39 расхождений по причинам."""

import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data/processed"
REP = ROOT / "data/reports"

# article_id -> причина
CAT = {
    "2346": "политические заявления",
    "181": "политические заявления",
    "1011": "политические заявления",
    "1776": "политические заявления",
    "291": "политические заявления",
    "191": "политические заявления",
    "1736": "политические заявления",
    "2486": "политические заявления",
    "1567": "политические заявления",
    "705": "выборы и явка",
    "374": "выборы и явка",
    "803": "выборы и явка",
    "535": "выборы и явка",
    "355": "выборы и явка",
    "1973": "военные сводки",
    "1928": "военные сводки",
    "2206": "военные сводки",
    "415": "военные сводки",
    "127": "предупреждения о здоровье",
    "1974": "предупреждения о здоровье",
    "367": "предупреждения о здоровье",
    "1140": "потенциальные угрозы",
    "195": "спортивные результаты",
    "1408": "экономические прогнозы",
    "1784": "экономические прогнозы",
    "1037": "экономические прогнозы",
    "1280": "смешанные события",
    "1659": "смешанные события",
    "1109": "другие причины",
    "366": "другие причины",
    "203": "другие причины",
    "1631": "другие причины",
    "1795": "другие причины",
    "1814": "другие причины",
    "2223": "другие причины",
    "1870": "другие причины",
    "1065": "другие причины",
    "11": "другие причины",
    "907": "другие причины",
}


def main():
    dis = list(csv.DictReader(open(PROC / "stage17_disagreements.csv", encoding="utf-8")))
    assert len(dis) == 39, len(dis)
    missing = [r["article_id"] for r in dis if r["article_id"] not in CAT]
    assert not missing, f"не категоризованы: {missing}"

    by_cat = {}
    for r in dis:
        by_cat.setdefault(CAT[r["article_id"]], []).append(
            {"article_id": r["article_id"], "title": r["title"],
             "first": r["first_manual_label"], "second": r["second_manual_label"],
             "adjudicated": r["adjudicated_label"]})

    counts = Counter(CAT[r["article_id"]] for r in dis)
    # какие классы путаются
    pair = Counter((r["first_manual_label"], r["second_manual_label"]) for r in dis)

    out = {
        "n_disagreements": len(dis),
        "by_cause": dict(counts),
        "confused_pairs": {f"{a}->{b}": v for (a, b), v in pair.items()},
        "detail": by_cat,
    }
    (REP / "stage18_disagreement_causes.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    print("=== по причинам ===")
    for k, v in counts.most_common():
        print(f"  {k}: {v}")
    print("\n=== путаемые классы (1-й -> 2-й) ===")
    for k, v in pair.most_common():
        print(f"  {k[0]} -> {k[1]}: {v}")


if __name__ == "__main__":
    main()