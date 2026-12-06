"""Stage 15 — отбор ~200 новых статей для ручной разметки (итого ~500).

Источник: data/processed/manual_labeling.csv + data/interim/merged.csv.
Исключаются:
  - 400 уже размеченных (pilot 100 + stage12 300) по article_id и заголовку;
  - дубликаты заголовков;
  - повторяющиеся события (один представитель на group_id).

Отбор 200: ~70% title-only / ~30% full-text, стратификация по темам и
источникам, приоритет aux-negative (для баланса negative), без назначения меток.
Метки НЕ используются как ground truth — только как вспомогательный сигнал.
"""

import csv
import json
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

SEED = 42
N_TARGET = 200
TITLE_ONLY_SHARE = 0.70
ROOT = Path(__file__).resolve().parent.parent


def load(p):
    with open(ROOT / p, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def norm(t):
    t = (t or "").lower().strip()
    t = re.sub(r"\d{1,2}:\d{2}\s*$", "", t)
    t = re.sub(r"[^\w\s]", " ", t, flags=re.UNICODE)
    return re.sub(r"\s+", " ", t).strip()


def is_degenerate_fulltext(text):
    """True, если полный текст — failed extraction (напр. '<p>Имя Фамилия</p>')."""
    t = (text or "").strip()
    if len(t) < 60:
        return True
    if re.fullmatch(r"<p>[^<]+</p>", t):
        return True
    return False


TOPICS = [
    ("спорт", ["матч", "команда", "чемпионат", "олимпиад", "гол", "побед", "тренер",
        "футбол", "хоккей", "теннис", "бокс", "спорт", "игрок", "турнир", "кубок",
        "лига", "нхл", "кхл", "рпл", "апл", "серия a", "гран-при", "фигурист",
        "пловчих", "плавание", "баскетбол", "волейбол", "регби", "дзюдо", "самбо",
        "шахмат", "уфс", "ufc", "атp", "wta", "нба", "формул", "гонк", "спартакиад",
        "универсиад", "чемпион", "серебрян", "золот", "бронзов", "медал"]),
    ("наука и технологии", ["учен", "исследован", "открыт", "технолог", "искусственн",
        " ии ", "робот", "космос", "спутник", "ракет", "гаджет", "смартфон", "интернет",
        "наук", "разработ", "нейросет", "алгоритм", "квантов", "батаре", "чип",
        "микрочип", "связь", "телескоп", "марс", "лун", "орбит"]),
    ("здравоохранение", ["врач", "болезн", "лечен", "лекарств", "вакцин", "вирус",
        "инфекц", "больниц", "пациент", "здоровь", "рак ", "ковид", "грипп", "эпидеми",
        "минздрав", "операц", "хирург", "терапи", "клиник", "медицин", "прививк",
        "заболеваем", "смертн", "осложнен"]),
    ("культура", ["фильм", "кино", "актер", "актрис", "режиссер", "музык", "певец",
        "певиц", "концерт", "театр", "музей", "выставк", "книг", "роман", "фестивал",
        "искусств", "картин", "сериал", "премьер", "альбом", "песн", "клип", "марк",
        "шекспир", "голливуд", "оскар", "грамм", "нобелевск", "пулитцер"]),
    ("экология", ["климат", "погод", "природ", "эколог", "загрязнен", "выброс", "лес",
        "наводнен", "паводок", "животн", "вид", "озеро", "река", "ледник", "потеплен",
        "мусор", "переработк", "заповедник", "ураган", "тайфун", "землетрясен",
        "извержени", "засух", "снег", "лёд", "лед", "туман", "мороз", "жара", "ливень",
        "гроза", "ветер"]),
    ("происшествия", ["дтп", "пожар", "взрыв", "стрельб", "убит", "погиб", "жертв",
        "пострадавш", "катастроф", "авари", "преступлен", "суд", "приговор", "задержан",
        "полицей", "полиция", "мчс", "спасател", "обрушен", "крушен", "разбой",
        "ограблен", "убийств", "терорист", "теракт", "нападен", "изнасилован",
        "похищен", "пропавш", "найден", "тело", "погибш", "ранен", "сгорел", "утонул",
        "арест", "обвинен", "мошенн", "краж", "хищен", "взятк", "коррупц", "фсб",
        "следствен", "прокуратур", "тцк", "сво", "бпла", "дрон", "ракетн", "обстрел",
        "удар по", "атак"]),
    ("экономика", ["рубл", "доллар", "цена", "цен", "банк", "цб", "ставк", "инфляц",
        "бизнес", "компани", "акци", "рынок", "доход", "зарплат", "налог", "бюджет",
        "экспорт", "импорт", "торговл", "нефть", "газ", "ввп", "эконом", "финанс",
        "инвест", "дивиденд", "кредит", "ипотек", "банкрот", "долг", "санкц",
        "поставк", "завод", "производств", "стройк", "жилье", "недвижимост", "скидк",
        "распродаж", "подорожан", "дешеве", "госзакупк", "тендер", "аукцион"]),
    ("международные отношения", ["украин", "сша", "китай", "европ", "nato", "нто",
        "оон", " ес ", "грузин", "молдав", "белорус", "казахстан", "турци", "израил",
        "иран", "коре", "япони", "германи", "франци", "великобритани", "польш",
        "венгри", "серби", "индия", "бразил", "армени", "азербайджан", "венесуэл",
        "кубин", "саммит", "переговор", "договор", "соглашен", "посол", "дипломат",
        "границ", "суверен", "независим", "республик", "федерац", "альянс", "союз",
        "трамп", "зеленск", "путин", "байден", "макрон", "госдеп", "пентагон",
        "кремль", "киев", "москва", "россия"]),
    ("политика", ["выбор", "президент", "правительств", "депутат", "госдум", "закон",
        "политик", "министр", "премьер", "кремль", "парти", "губернатор", "мэр",
        "чиновник", "сенат", "конгресс", "администрац", "постановлен", "указ",
        "регламент", "дум", "избир", "явк", "бюллетен", "кандидат", "совет федерац",
        "минобороны", "минэконом", "вице-премьер", "полпред", "спикер", "лидер",
        "оппозиц", "отставк", "назнач", "инаугурац", "импичмент"]),
]
COMPILED = [(n, k) for n, k in TOPICS]


def classify(title):
    t = norm(title)
    for name, kws in COMPILED:
        for k in kws:
            if k in t:
                return name
    return "прочее/общее"


def main():
    manual = load("data/processed/manual_labeling.csv")
    pilot = load("data/processed/pilot_manual_labeling.csv")
    s12 = load("data/processed/stage12_manual_labeling.csv")
    merged = {r["article_id"]: r for r in load("data/interim/merged.csv")}
    raw = {r["article_id"]: r for r in load("data/raw/moodnews_export.csv")}

    labeled_ids = {r["article_id"] for r in pilot} | {r["article_id"] for r in s12}
    labeled_norm = {norm(r["title"]) for r in pilot} | {norm(r["title"]) for r in s12}

    seen = set()
    clean = []
    dup = coll = deg = 0
    for r in manual:
        aid = r["article_id"]
        if aid in labeled_ids:
            continue
        nt = norm(r["title"])
        if nt in labeled_norm:
            coll += 1
            continue
        if nt in seen:
            dup += 1
            continue
        seen.add(nt)
        m = merged[aid]
        text_source = "full_text" if m["title_only"] == "False" else "title_only"
        text_val = r["available_text"]
        # Отбрасываем full_text с вырожденным текстом (сбой извлечения)
        if text_source == "full_text" and is_degenerate_fulltext(text_val):
            deg += 1
            continue
        clean.append({
            "article_id": aid, "url": r["url"], "title": r["title"],
            "text": text_val,
            "text_source": text_source,
            "source": m["source"], "published_at": m["published_at"],
            "topic": classify(r["title"]),
            "group_id": m["group_id"],
            "original_label": (r.get("original_label") or "").strip(),
            "ai_label": (r.get("ai_label") or "").strip(),
            "predicted_label": (raw[aid].get("sentiment_label") or "").strip(),
            "aux_negative": (r.get("ai_label") or "").strip() == "negative"
                            or (r.get("original_label") or "").strip() == "negative",
            "title_len": len((r["title"] or "").strip()),
        })

    # Дедупликация событий: один представитель на group_id
    seen_groups = set()
    pool = []
    event_dedup = 0
    for r in clean:
        key = r["group_id"] if r["group_id"] else "id:" + r["article_id"]
        if key in seen_groups:
            event_dedup += 1
            continue
        seen_groups.add(key)
        pool.append(r)

    rng = random.Random(SEED)
    n_to = round(N_TARGET * TITLE_ONLY_SHARE)   # 140
    n_ft = N_TARGET - n_to                       # 60

    def select_bucket(bucket, target):
        by_topic = defaultdict(list)
        for r in bucket:
            by_topic[r["topic"]].append(r)
        # aux-negative вперёд, остальные — перемешать
        for t in by_topic:
            neg = [r for r in by_topic[t] if r["aux_negative"]]
            oth = [r for r in by_topic[t] if not r["aux_negative"]]
            rng.shuffle(oth)
            by_topic[t] = neg + oth
        order = sorted(by_topic.keys())
        selected = []
        remaining = target
        while remaining > 0 and any(by_topic[t] for t in order):
            for t in order:
                if remaining <= 0:
                    break
                if by_topic[t]:
                    selected.append(by_topic[t].pop(0))
                    remaining -= 1
        return selected

    to_pool = [r for r in pool if r["text_source"] == "title_only"]
    ft_pool = [r for r in pool if r["text_source"] == "full_text"]
    selected = select_bucket(to_pool, n_to) + select_bucket(ft_pool, n_ft)

    proc = ROOT / "data/processed"
    rep = ROOT / "data/reports"

    ann_cols = ["article_id", "url", "title", "text", "available_text", "text_source",
                "source", "published_at", "topic", "manual_label",
                "manual_needs_context", "review_status", "annotator_comment"]
    with open(proc / "stage15_manual_labeling.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=ann_cols)
        w.writeheader()
        for r in selected:
            w.writerow({
                "article_id": r["article_id"], "url": r["url"], "title": r["title"],
                "text": r["text"],
                "available_text": "да" if r["text_source"] == "full_text" else "нет",
                "text_source": r["text_source"], "source": r["source"],
                "published_at": r["published_at"], "topic": r["topic"],
                "manual_label": "", "manual_needs_context": "",
                "review_status": "pending", "annotator_comment": "",
            })

    tech_cols = ["article_id", "url", "title", "text_source", "source", "published_at",
                 "topic", "group_id", "original_label", "ai_label", "predicted_label",
                 "aux_negative", "title_len"]
    with open(proc / "stage15_technical_aux.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=tech_cols)
        w.writeheader()
        for r in selected:
            w.writerow({k: r[k] for k in tech_cols})

    def dist(rows, key):
        return dict(Counter(r[key] for r in rows))

    stats = {
        "seed": SEED,
        "labeled_excluded": len(labeled_ids),
        "dup_excluded": dup,
        "labeled_title_collision_excluded": coll,
        "degenerate_fulltext_excluded": deg,
        "clean_pool": len(clean),
        "event_dedup_excluded": event_dedup,
        "pool_after_event_dedup": len(pool),
        "selected": len(selected),
        "n_title_only": sum(1 for r in selected if r["text_source"] == "title_only"),
        "n_full_text": sum(1 for r in selected if r["text_source"] == "full_text"),
        "by_source": dist(selected, "source"),
        "by_topic": dist(selected, "topic"),
        "by_text_source": dist(selected, "text_source"),
        "aux_negative_selected": sum(1 for r in selected if r["aux_negative"]),
        "aux_negative_available": sum(1 for r in pool if r["aux_negative"]),
        "title_len": {
            "min": min(r["title_len"] for r in selected),
            "max": max(r["title_len"] for r in selected),
            "short_lt40": sum(1 for r in selected if r["title_len"] < 40),
            "mid_40_70": sum(1 for r in selected if 40 <= r["title_len"] < 70),
            "long_ge70": sum(1 for r in selected if r["title_len"] >= 70),
        },
        "unique_groups": len({r["group_id"] for r in selected if r["group_id"]}),
    }
    (rep / "stage15_selection_stats.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()