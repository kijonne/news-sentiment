"""Stage 23.2.1 — сборка каталога positive-кандидатов (v4, только анализ).

Категории: strong_positive_candidates / needs_context / likely_neutral.
Метки НЕ назначаются. Источник: raw − v3 − test. Группа события: group_id из merged.
"""

import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data/processed"

# Исключённые как event-дубли (1383 = то же событие, что 1317 в v3, см. Stage 23.2.2)
EXCLUDE = {"1383"}

# --- курируемые категории (article_id -> (category, reason)) ---
STRONG = {
    "1383": "ЕС снял санкции — реализованное позитивное последствие (снятие санкций) → positive по v4",
}
NEEDS = {
    "1573": "Возможность сэкономить на ремонте — потенциальная выгода для людей, но маркетинговое предложение; нужен контекст",
    "2201": "Задержан организатор схемы 'бумажный НДС' — успех правоохранителей, но базовое событие (мошенничество) негативное; нужен контекст",
    "2226": "Задержаны супруги за издевательства над 21 ребёнком — задержание виновных (позитив), но базовое событие тяжёлое; нужен контекст",
    "2567": "Приговор 9 лет помощнику — реализованное правосудие (позитив), но зависит от характера преступления; нужен контекст",
    "1515": "Задержан боевик ВСУ за продажу оружия — задержание виновного, но военный контекст; нужен контекст",
    "1982": "Россиянин выслушал приговор за защиту женщины — смешанный исход; нужен контекст",
    "749": "Задержан мужчина, устроивший стрельбу — задержание виновного (позитив), но событие негативное; нужен контекст",
    "2772": "Задержаны трое из окружения стрелявшего — задержание, но контекст теракта; нужен контекст",
    "2603": "Задержан житель за подготовку подрыва — предотвращение теракта (позитив), нужен контекст",
    "2245": "Ликвидирован медведь у кафе — меры безопасности, но гибель животного; смешанно",
    "1131": "Ликвидированы волки — меры безопасности, но гибель животных; смешанно",
}

# --- ключевые слова для обоснования likely_neutral ---
REASON_RULES = [
    (r"выбор|голосован|экзитпол|явк|МГИК|Госдум|ландтаг|президент.*выбор", "Выборы/голосование/явка → neutral по v4 §4"),
    (r"заявил|назвал|призвал|поздравил|отреагировал|рассказал|оценил|прокомментировал", "Заявление/оценка/реакция без действия → neutral по v4 §3"),
    (r"трансфер|перешел в|нашел новый клуб|получили визы|приостановил карьеру|нейтральный статус", "Трансфер/карьерное изменение → neutral"),
    (r"запустил|запустили|ввели|сервис|платформ|навигатор|зонд|ИИ-систем|распродаж|грант", "Запуск продукта/сервиса — информационное → neutral"),
    (r"ничь|проиграл|поражени|вырвал ничью|завершилось вничью", "Ничья/поражение → neutral"),
    (r"не выжил|не выжила|погиб|смерт|умер|пострадали|пострадал", "Гибель/страдание → негативное событие (не positive)"),
    (r"пожар|взорвал|сдетонир|рванули|авария|перевернул|сход с рельсов|задержали движен|задержали рейс", "Авария/ЧС → негативное (не positive)"),
    (r"разгромили могилы|вандал|издевательства|насили|мошенническ|обман", "Вандализм/насилие/мошенничество → негативное (не positive)"),
    (r"задержал|задержали|приговор|обжалов|приостанов", "Задержание/приговор без явного позитивного итога → neutral/needs_context"),
    (r"убыток|рванули|травм|беременност|уход|снялись", "Нейтральное/негативное событие → neutral"),
]


def load(p):
    with open(p, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def reason_for(title, text):
    t = title + " " + text
    for pat, reason in REASON_RULES:
        if re.search(pat, t, re.I):
            return reason
    return "Информационное/нейтральное сообщение без реализованного позитивного последствия → neutral"


def main():
    raw = load(PROC.parent / "raw/moodnews_export.csv")
    v3 = load(PROC / "moodnews_manual_dataset_v3.csv")
    test = load(PROC / "stage20_independent_test.csv")
    merged = {r["article_id"]: r for r in load(PROC.parent / "interim/merged.csv")}
    used = {r["article_id"] for r in v3} | {r["article_id"] for r in test if r["article_id"]}
    byid = {r["article_id"]: r for r in raw if r["article_id"] not in used}

    # union 87 кандидатов (те же фильтры, что в аудите)
    ids = set(STRONG) | set(NEEDS)
    gp = [r"выиграл\w*\s+(?:чемпион|золото|кубок|турнир|финал|матч)", r"стала?\s+чемпион",
          r"спас\w*\s+\w+", r"нашли\s+жив\w*", r"выжил\w*", r"не\s+пострадал",
          r"снял\w*\s+санкции", r"отмен\w*\s+санкции", r"вылеч\w*", r"ученые\s+нашли",
          r"приговор\w*\s+\w+", r"задержал\w*\s+\w+", r"поймал\w*\s+\w+",
          r"ликвидир\w*\s+\w+", r"завершил\w*\s+\w+", r"запустил\w*\s+\w+",
          r"вернул\w*\s+\w+", r"чемпион\w*\s+(?:мира|европы|страны|россии)"]
    for r in byid.values():
        t = r["title"] + " " + (r.get("content") or "") + " " + (r.get("summary") or "")
        if any(re.search(p, t, re.I) for p in gp):
            ids.add(r["article_id"])
    for p in [r"победил", r"побед", r"разгромил", r"сэкономить", r"выжил", r"спас", r"приговор", r"задержал", r"ликвидир"]:
        for r in byid.values():
            if re.search(p, r["title"], re.I):
                ids.add(r["article_id"])

    rows = []
    for aid in ids:
        if aid in EXCLUDE:
            continue
        r = byid.get(aid)
        if not r:
            continue
        body = (r.get("content") or r.get("summary") or "").strip()
        text = body if body else r["title"]
        m = merged.get(aid, {})
        if aid in STRONG:
            cat, reason = "strong_positive_candidates", STRONG[aid]
        elif aid in NEEDS:
            cat, reason = "needs_context", NEEDS[aid]
        else:
            cat, reason = "likely_neutral", reason_for(r["title"], body)
        rows.append({
            "article_id": aid, "title": r["title"], "text": text,
            "source": r.get("source", ""), "event_group": m.get("group_id", ""),
            "candidate_category": cat, "reason": reason,
        })

    order = {"strong_positive_candidates": 0, "needs_context": 1, "likely_neutral": 2}
    rows.sort(key=lambda x: (order[x["candidate_category"]],
                             int(x["article_id"]) if x["article_id"].isdigit() else 0))
    cols = ["article_id", "title", "text", "source", "event_group", "candidate_category", "reason"]
    with open(PROC / "stage23_2_positive_candidates.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)

    from collections import Counter
    print("total candidates:", len(rows))
    print("by category:", dict(Counter(r["candidate_category"] for r in rows)))
    print("unique event_group (non-empty):", len({r["event_group"] for r in rows if r["event_group"]}))
    print("unique article_id:", len({r["article_id"] for r in rows}) == len(rows))
    # sanity: no test/v3 ids
    print("overlap with v3/test:", len({r["article_id"] for r in rows} & used))


if __name__ == "__main__":
    main()