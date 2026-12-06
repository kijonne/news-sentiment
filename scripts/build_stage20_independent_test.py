"""Stage 20.3 — формирование независимой тестовой выборки (80–100).

Источник: неиспользованный пул (2706 − использованные v1/v2/v3 + Stage14/17).
Исключения: использованные id, дубликаты title, дубликаты событий (group_id),
неинформативные заголовки. Метки НЕ проставляются (остаются пустыми).
Стратификация: по источнику и теме + равномерный разброс по датам (seed 42).
Без искусственного баланса классов (истинные метки неизвестны).
"""

import csv
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data/processed"

SEED = 42
TARGET = 90


def load(p):
    return list(csv.DictReader(open(p, encoding="utf-8")))


def ids(p):
    return {r["article_id"] for r in load(p)}


def norm(t):
    t = (t or "").lower().strip()
    t = re.sub(r"\d{1,2}:\d{2}\s*$", "", t)
    t = re.sub(r"[^\w\s]", " ", t, flags=re.UNICODE)
    return re.sub(r"\s+", " ", t).strip()


def is_degenerate(t):
    t = (t or "").strip()
    if not t:
        return True
    if re.fullmatch(r"<p>[^<]+</p>", t):
        return True
    if len(re.sub(r"<[^>]+>", "", t).strip()) < 15:
        return True
    return False


def informative_title(t):
    t = (t or "").strip()
    if len(t) < 12:
        return False
    if len(re.findall(r"\w+", t)) < 2:
        return False
    return True


TOPICS = [
    ("спорт", ["матч", "команда", "чемпионат", "олимпиад", "гол", "побед", "тренер", "футбол",
        "хоккей", "теннис", "бокс", "спорт", "игрок", "турнир", "кубок", "лига", "нхл", "кхл",
        "рпл", "апл", "гран-при", "фигурист", "плавание", "баскетбол", "волейбол", "регби",
        "дзюдо", "самбо", "шахмат", "уфс", "ufc", "атp", "wta", "нба", "формул", "гонк",
        "чемпион", "серебрян", "золот", "бронзов", "медал"]),
    ("наука и технологии", ["учен", "исследован", "открыт", "технолог", "искусственн", " ии ",
        "робот", "космос", "спутник", "ракет", "гаджет", "смартфон", "интернет", "наук",
        "разработ", "нейросет", "алгоритм", "квантов", "батаре", "чип", "связь", "телескоп",
        "марс", "лун", "орбит"]),
    ("здравоохранение", ["врач", "болезн", "лечен", "лекарств", "вакцин", "вирус", "инфекц",
        "больниц", "пациент", "здоровь", "рак ", "ковид", "грипп", "эпидеми", "минздрав",
        "операц", "хирург", "терапи", "клиник", "медицин", "прививк", "заболеваем"]),
    ("культура", ["фильм", "кино", "актер", "актрис", "режиссер", "музык", "певец", "певиц",
        "концерт", "театр", "музей", "выставк", "книг", "роман", "фестивал", "искусств",
        "картин", "сериал", "премьер", "альбом", "песн", "клип", "оскар", "грамм"]),
    ("экология", ["климат", "погод", "природ", "эколог", "загрязнен", "выброс", "лес",
        "наводнен", "паводок", "животн", "озеро", "река", "ледник", "потеплен", "мусор",
        "переработк", "заповедник", "ураган", "тайфун", "землетрясен", "засух", "снег",
        "лёд", "лед", "туман", "мороз", "жара", "ливень", "гроза", "ветер"]),
    ("происшествия", ["дтп", "пожар", "взрыв", "стрельб", "убит", "погиб", "жертв",
        "пострадавш", "катастроф", "авари", "преступлен", "суд", "приговор", "задержан",
        "полицей", "полиция", "мчс", "спасател", "обрушен", "крушен", "разбой", "ограблен",
        "убийств", "теракт", "нападен", "похищен", "пропавш", "найден", "тело", "погибш",
        "ранен", "сгорел", "утонул", "арест", "обвинен", "мошенн", "краж", "хищен", "взятк",
        "коррупц", "фсб", "следствен", "прокуратур", "сво", "бпла", "дрон", "ракетн",
        "обстрел", "удар по", "атак"]),
    ("экономика", ["рубл", "доллар", "цена", "цен", "банк", "цб", "ставк", "инфляц", "бизнес",
        "компани", "акци", "рынок", "доход", "зарплат", "налог", "бюджет", "экспорт",
        "импорт", "торговл", "нефть", "газ", "ввп", "эконом", "финанс", "инвест", "кредит",
        "ипотек", "банкрот", "долг", "санкц", "поставк", "завод", "производств", "стройк",
        "жилье", "недвижимост", "скидк", "распродаж", "подорожан", "дешеве"]),
    ("международные отношения", ["украин", "сша", "китай", "европ", "nato", "оон", " ес ",
        "грузин", "молдав", "белорус", "казахстан", "турци", "израил", "иран", "коре",
        "япони", "германи", "франци", "великобритани", "польш", "венгри", "серби", "индия",
        "бразил", "армени", "азербайджан", "венесуэл", "кубин", "саммит", "переговор",
        "договор", "соглашен", "посол", "дипломат", "границ", "суверен", "республик",
        "федерац", "альянс", "союз", "трамп", "зеленск", "путин", "байден", "макрон",
        "госдеп", "пентагон", "кремль", "киев", "москва", "россия"]),
    ("политика", ["выбор", "президент", "правительств", "депутат", "госдум", "закон",
        "политик", "министр", "премьер", "кремль", "парти", "губернатор", "мэр", "чиновник",
        "сенат", "конгресс", "администрац", "постановлен", "указ", "дум", "избир", "явк",
        "бюллетен", "кандидат", "минобороны", "спикер", "лидер", "оппозиц", "отставк"]),
]


def classify(title):
    t = norm(title)
    for name, kws in TOPICS:
        for k in kws:
            if k in t:
                return name
    return "прочее/общее"


def main():
    used = set()
    for p in ["moodnews_manual_dataset_v1.csv", "moodnews_manual_dataset_v2.csv",
              "moodnews_manual_dataset_v3.csv"]:
        used |= ids(PROC / p)
    for p in ["stage14_train.csv", "stage14_validation.csv", "stage14_test.csv",
              "stage17_train.csv", "stage17_validation.csv", "stage17_test.csv"]:
        used |= ids(PROC / p)

    manual = load(PROC / "manual_labeling.csv")
    merged = {r["article_id"]: r for r in csv.DictReader(open(ROOT / "data/interim/merged.csv", encoding="utf-8"))}

    pool = []
    seen_titles = set()
    seen_groups = set()
    excl_reasons = Counter()
    for r in manual:
        aid = r["article_id"]
        if aid in used:
            excl_reasons["used_in_v1v2v3_or_stage14_17"] += 1
            continue
        title = r["title"]
        if not informative_title(title):
            excl_reasons["uninformative_title"] += 1
            continue
        nt = norm(title)
        if nt in seen_titles:
            excl_reasons["dup_title"] += 1
            continue
        m = merged.get(aid, {})
        gid = (r.get("group_id") or m.get("group_id") or "").strip()
        if gid and gid in seen_groups:
            excl_reasons["dup_event_group"] += 1
            continue
        raw = r.get("available_text", "")
        text = title if is_degenerate(raw) else raw.strip()
        pool.append({
            "article_id": aid, "title": title, "text": text,
            "text_source": "full_text" if (m.get("title_only") == "False" and not is_degenerate(raw)) else "title_only",
            "source": m.get("source", ""), "published_at": m.get("published_at", ""),
            "topic": classify(title), "url": r.get("url", m.get("url", "")),
            "group_id": gid,
        })
        seen_titles.add(nt)
        if gid:
            seen_groups.add(gid)

    print("Неиспользованный пул (после исключений):", len(pool))
    print("Причины исключения:", dict(excl_reasons))
    print("По источникам:", dict(Counter(p["source"] for p in pool)))

    # Стратификация по ТЕМЕ (пол по 5 + пропорциональный добор), затем
    # равномерный разброс по дате внутри темы и ротация по источникам.
    by_topic = defaultdict(list)
    for p in pool:
        by_topic[p["topic"]].append(p)

    topics = list(by_topic.keys())
    avail = {t: len(by_topic[t]) for t in topics}
    total_avail = sum(avail.values())

    FLOOR = 5
    alloc = {t: min(FLOOR, avail[t]) for t in topics}
    remaining = TARGET - sum(alloc.values())
    # пропорционально размеру темы
    for t in topics:
        alloc[t] += remaining * avail[t] / total_avail
    # округление и стабилизация суммы к TARGET
    alloc = {t: int(round(v)) for t, v in alloc.items()}
    while sum(alloc.values()) < TARGET:
        t = max(topics, key=lambda k: avail[k] - alloc[k])
        alloc[t] += 1
    while sum(alloc.values()) > TARGET:
        t = max(topics, key=lambda k: alloc[k] - min(FLOOR, avail[k]))
        if alloc[t] <= min(FLOOR, avail[t]):
            break
        alloc[t] -= 1

    selected = []
    for t in topics:
        lst = by_topic[t]
        n = min(alloc[t], len(lst))
        # равномерный разброс по дате
        lst.sort(key=lambda x: (x["published_at"], x["source"], x["article_id"]))
        k = len(lst)
        if n >= k:
            picked = lst
        else:
            idxs = [round(i * (k - 1) / (n - 1)) for i in range(n)] if n > 1 else [0]
            picked = [lst[i] for i in sorted(set(idxs))]
        selected.extend(picked)

    # финальный детерминированный порядок
    selected.sort(key=lambda x: x["article_id"])
    # усечение/добор до TARGET
    if len(selected) > TARGET:
        selected = selected[:TARGET]

    cols = ["article_id", "title", "text", "text_source", "source", "published_at",
            "topic", "url", "group_id", "manual_label", "second_manual_label",
            "second_manual_needs_context", "annotator_comment"]
    rows = []
    for p in selected:
        rows.append({
            "article_id": p["article_id"], "title": p["title"], "text": p["text"],
            "text_source": p["text_source"], "source": p["source"],
            "published_at": p["published_at"], "topic": p["topic"], "url": p["url"],
            "group_id": p["group_id"],
            "manual_label": "", "second_manual_label": "",
            "second_manual_needs_context": "", "annotator_comment": "",
        })

    with open(PROC / "stage20_independent_test.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)

    print("\nВыбрано:", len(rows))
    print("По источникам:", dict(Counter(r["source"] for r in rows)))
    print("По темам:", dict(Counter(r["topic"] for r in rows)))
    print("По text_source:", dict(Counter(r["text_source"] for r in rows)))
    dates = sorted(r["published_at"] for r in rows if r["published_at"])
    print("Диапазон дат:", dates[0], "->", dates[-1])
    print("manual_label пуст:", all(r["manual_label"] == "" for r in rows))
    print("second_manual_label пуст:", all(r["second_manual_label"] == "" for r in rows))


if __name__ == "__main__":
    main()