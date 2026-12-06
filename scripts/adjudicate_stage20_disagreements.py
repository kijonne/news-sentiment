"""Stage 20.4 — adjudication 31 разногласий по v4 (документировано).

Не изменяет метки человека в v3/тесте. Только фиксирует разрешённую метку.
"""

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data/processed"
REP = ROOT / "data/reports"

# article_id -> (adjudicated_label, обоснование)
ADJ = {
    "1062": ("neutral", "Регистрация бренда — информационное сообщение"),
    "1109": ("neutral", "Статистика роста клубов — информационное"),
    "1149": ("neutral", "Регистрация товарного знака — информационное"),
    "1170": ("neutral", "Открытие видов рыб — научно-информационное"),
    "1189": ("neutral", "Заявление Трампа — намерение/прогноз"),
    "1210": ("neutral", "Информационное сообщение о панике, без события"),
    "1350": ("neutral", "Заявление/намерение Трампа"),
    "14": ("neutral", "Призыв США — заявление"),
    "1576": ("neutral", "Природное явление без наступившего ущерба"),
    "1689": ("neutral", "Информационное сообщение"),
    "18": ("neutral", "Призыв к учениям — заявление"),
    "1814": ("neutral", "Меры по ликвидации — информационное"),
    "1824": ("positive", "Научно-медицинский результат (восстановление мозга)"),
    "1855": ("neutral", "Информационное сообщение WSJ"),
    "186": ("neutral", "Информационное сообщение о беспокойстве"),
    "188": ("negative", "Госпитализация — негативное событие"),
    "2084": ("neutral", "Информационное сообщение о раскрытии"),
    "2139": ("positive", "Задержание организатора схемы — успех правоохранителей"),
    "2297": ("negative", "Массовые протесты и издевательский ответ — негатив"),
    "2353": ("neutral", "Подозрение — информационное"),
    "24": ("neutral", "Заявление/информационное"),
    "2492": ("negative", "Стрельба в военкомате — негативное событие"),
    "2659": ("positive", "Укрепление рубля — положительный экономический результат"),
    "2753": ("negative", "Баррикады перед манифестацией — негатив"),
    "358": ("positive", "Серьёзно не пострадал — благополучный исход"),
    "388": ("neutral", "Открытие пункта размещения — реакция на ЧС"),
    "466": ("neutral", "Закрытие участков — информационное"),
    "527": ("neutral", "Явка/голосование — информационное"),
    "597": ("neutral", "Смешанное событие (для одной стороны успех, для другой — нет)"),
    "759": ("neutral", "Активность на выборах — информационное"),
    "942": ("neutral", "Заявление Путина"),
}


def main():
    m = json.load(open(REP / "stage20_4_blind_agreement_metrics.json", encoding="utf-8"))
    dis = m["disagreements"]
    assert len(dis) == 31, len(dis)
    missing = [d["article_id"] for d in dis if d["article_id"] not in ADJ]
    assert not missing, f"нет adjudication: {missing}"

    cols = ["article_id", "title", "first_label", "second_label", "adjudicated_label", "reason"]
    rows = []
    for d in dis:
        adj, reason = ADJ[d["article_id"]]
        rows.append({"article_id": d["article_id"], "title": d["title"],
                     "first_label": d["first"], "second_label": d["second"],
                     "adjudicated_label": adj, "reason": reason})
    with open(PROC / "stage20_4_adjudicated_disagreements.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)

    from collections import Counter
    print("Adjudicated:", len(rows))
    print("Итоговые метки:", dict(Counter(r["adjudicated_label"] for r in rows)))
    agree_second = sum(1 for r in rows if r["adjudicated_label"] == r["second_label"])
    print(f"Совпало со 2-м (AI): {agree_second}/31")


if __name__ == "__main__":
    main()