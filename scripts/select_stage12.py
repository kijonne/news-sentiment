"""Stage 12 — отбор 300 новых статей для ручной разметки MoodNews.

Источник: data/processed/manual_labeling.csv (2706) + data/interim/merged.csv
(для source / published_at / title_only).

Исключаются:
  - article_id из пилота (pilot_manual_labeling.csv, 100);
  - дубликаты заголовков (точные и нормализованные);
  - строка, чей заголовок совпадает с заголовком из пилота.

Отбор 300: ~70% title-only / ~30% full-text, со стратификацией по темам
и источникам, с включением всех доступных «positive-signal» статей
(ai_label==positive) как вспомогательного сигнала разнообразия — БЕЗ
назначения меток.

Создаёт:
  data/processed/stage12_manual_labeling.csv      (300, для аннотатора)
  data/processed/stage12_second_annotator.csv     (60, слепой, для 2-го аннотатора)
  data/processed/stage12_technical_aux.csv        (технический, НЕ для аннотатора)
  data/reports/stage12_selection_stats.json       (сводная статистика)
"""

import csv
import json
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

SEED = 42
N_TARGET = 300
N_SECOND = 60
TITLE_ONLY_SHARE = 0.70

ROOT = Path(__file__).resolve().parent.parent


def load(path):
    with open(ROOT / path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def norm(t):
    t = (t or "").lower().strip()
    t = re.sub(r"\d{1,2}:\d{2}\s*$", "", t)  # trailing HH:MM
    t = re.sub(r"[^\w\s]", " ", t, flags=re.UNICODE)
    return re.sub(r"\s+", " ", t).strip()


# --- Эвристический классификатор тем (по ключевым словам) ---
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
COMPILED = [(name, kws) for name, kws in TOPICS]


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
    merged = {r["article_id"]: r for r in load("data/interim/merged.csv")}
    raw = {r["article_id"]: r for r in load("data/raw/moodnews_export.csv")}

    pilot_ids = {r["article_id"] for r in pilot}
    pilot_norm = {norm(r["title"]) for r in pilot}

    # --- Очистка пула ---
    seen = set()
    clean = []
    dup_excluded = 0
    pilot_title_collision = 0
    for r in manual:
        aid = r["article_id"]
        nt = norm(r["title"])
        if aid in pilot_ids:
            continue
        if nt in pilot_norm:
            pilot_title_collision += 1
            continue
        if nt in seen:
            dup_excluded += 1
            continue
        seen.add(nt)
        m = merged[aid]
        clean.append({
            "article_id": aid,
            "url": r["url"],
            "title": r["title"],
            "text": r["available_text"],
            "text_source": "full_text" if m["title_only"] == "False" else "title_only",
            "source": m["source"],
            "published_at": m["published_at"],
            "topic": classify(r["title"]),
            "original_label": (r.get("original_label") or "").strip(),
            "ai_label": (r.get("ai_label") or "").strip(),
            "predicted_label": (raw[aid].get("sentiment_label") or "").strip(),
            "auto_needs_context": (r.get("original_label") or "").strip() == "",
            "title_len": len((r["title"] or "").strip()),
            "positive_signal": (r.get("ai_label") or "").strip() == "positive"
                               or (r.get("original_label") or "").strip() == "positive",
        })

    # --- Отбор 300 ---
    rng = random.Random(SEED)
    n_title_only_target = round(N_TARGET * TITLE_ONLY_SHARE)   # 210
    n_full_target = N_TARGET - n_title_only_target             # 90

    def select_bucket(bucket, target):
        # positive-signal сначала
        selected = [r for r in bucket if r["positive_signal"]]
        sel_ids = {r["article_id"] for r in selected}
        by_topic = defaultdict(list)
        for r in bucket:
            if r["article_id"] in sel_ids:
                continue
            by_topic[r["topic"]].append(r)
        for t in by_topic:
            rng.shuffle(by_topic[t])
        topic_order = sorted(by_topic.keys())
        remaining = target - len(selected)
        while remaining > 0 and any(by_topic[t] for t in topic_order):
            for t in topic_order:
                if remaining <= 0:
                    break
                if by_topic[t]:
                    selected.append(by_topic[t].pop())
                    remaining -= 1
        return selected

    title_only_pool = [r for r in clean if r["text_source"] == "title_only"]
    full_pool = [r for r in clean if r["text_source"] == "full_text"]

    sel_title = select_bucket(title_only_pool, n_title_only_target)
    sel_full = select_bucket(full_pool, n_full_target)
    selected = sel_title + sel_full

    # --- Второй аннотатор: 60 = 20%, стратифицированно по темам/типам ---
    rng2 = random.Random(SEED + 1)
    by_topic2 = defaultdict(list)
    for r in selected:
        by_topic2[r["topic"]].append(r)
    for t in by_topic2:
        rng2.shuffle(by_topic2[t])
    topic_order2 = sorted(by_topic2.keys())
    second = []
    remaining = N_SECOND
    while remaining > 0 and any(by_topic2[t] for t in topic_order2):
        for t in topic_order2:
            if remaining <= 0:
                break
            if by_topic2[t]:
                second.append(by_topic2[t].pop())
                remaining -= 1

    # --- Запись файлов ---
    proc = ROOT / "data/processed"
    rep = ROOT / "data/reports"

    # 1) Файл для аннотатора (без авто-меток)
    ann_cols = ["article_id", "url", "title", "text", "available_text", "text_source",
                "source", "published_at", "topic", "manual_label",
                "manual_needs_context", "review_status", "annotator_comment"]
    with open(proc / "stage12_manual_labeling.csv", "w", newline="", encoding="utf-8") as f:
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

    # 2) Слепой файл второго аннотатора
    sec_cols = ["article_id", "title", "text", "available_text",
                "second_manual_label", "second_manual_needs_context", "annotator_comment"]
    with open(proc / "stage12_second_annotator.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=sec_cols)
        w.writeheader()
        for r in second:
            w.writerow({
                "article_id": r["article_id"], "title": r["title"], "text": r["text"],
                "available_text": "да" if r["text_source"] == "full_text" else "нет",
                "second_manual_label": "", "second_manual_needs_context": "",
                "annotator_comment": "",
            })

    # 3) Технический файл (с вспомогательными метками, НЕ для аннотатора)
    tech_cols = ["article_id", "url", "title", "text_source", "source", "published_at",
                 "topic", "original_label", "ai_label", "predicted_label",
                 "positive_signal", "title_len"]
    with open(proc / "stage12_technical_aux.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=tech_cols)
        w.writeheader()
        for r in selected:
            w.writerow({k: r[k] for k in tech_cols})
    with open(proc / "stage12_second_annotator_aux.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=tech_cols)
        w.writeheader()
        for r in second:
            w.writerow({k: r[k] for k in tech_cols})

    # --- Статистика ---
    def dist(rows, key):
        return dict(Counter(r[key] for r in rows))

    stats = {
        "seed": SEED,
        "pool_total": len(manual),
        "pilot_excluded": len(pilot_ids),
        "dup_excluded": dup_excluded,
        "pilot_title_collision_excluded": pilot_title_collision,
        "clean_pool": len(clean),
        "selected": len(selected),
        "n_title_only": sum(1 for r in selected if r["text_source"] == "title_only"),
        "n_full_text": sum(1 for r in selected if r["text_source"] == "full_text"),
        "by_source": dist(selected, "source"),
        "by_topic": dist(selected, "topic"),
        "by_text_source": dist(selected, "text_source"),
        "positive_signal_selected": sum(1 for r in selected if r["positive_signal"]),
        "positive_signal_available": sum(1 for r in clean if r["positive_signal"]),
        "title_len": {
            "min": min(r["title_len"] for r in selected),
            "max": max(r["title_len"] for r in selected),
            "short_lt40": sum(1 for r in selected if r["title_len"] < 40),
            "mid_40_70": sum(1 for r in selected if 40 <= r["title_len"] < 70),
            "long_ge70": sum(1 for r in selected if r["title_len"] >= 70),
        },
        "second_annotator": {
            "n": len(second),
            "by_source": dist(second, "source"),
            "by_topic": dist(second, "topic"),
            "by_text_source": dist(second, "text_source"),
            "positive_signal": sum(1 for r in second if r["positive_signal"]),
        },
    }
    (rep / "stage12_selection_stats.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()