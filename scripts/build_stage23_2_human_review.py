"""Stage 23.2.2 — подготовка файла ручной v4-разметки для 11 needs_context.

Столбцы: article_id, title, full_text, source, published_at, event_description,
context_needed, manual_v4_label (пусто), annotator_comment (пусто),
review_status=pending_human_review.
Метки НЕ назначаются.
"""

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data/processed"

# article_id -> (event_description, context_needed)
META = {
    "1573": ("Россиянам предложена возможность сэкономить на ремонте автомобиля",
             "Суть предложения (акция/скидка/компенсация), кто и на каких условиях получает выгоду, реализована ли она — есть ли позитивное последствие для людей (v4 §2), а не только маркетинговый анонс"),
    "2201": ("Задержан предполагаемый организатор крупнейшей в России площадки «бумажного НДС»",
             "Подтверждено ли задержание/вина, масштаб ущерба; успех правоохранителей с позитивным итогом или событие остаётся негативным (мошенничество)"),
    "2226": ("Задержаны супруги, подозреваемые в издевательствах над 21 ребёнком",
             "Детали: подтверждено ли задержание, в чём обвинение; есть ли позитивный итог для детей (защита/спасение) или базовое событие (насилие) перевешивает"),
    "2567": ("Суд приговорил жителя Москвы к 9 годам колонии за мошенничество (за деньги обещал помощь в уклонении от службы в зоне СВО)",
             "Есть полный текст. Контекст: является ли приговор справедливым/позитивным для общества (v4 относит приговор к позитивным при восстановлении справедливости) или событие негативное (мошенничество)"),
    "1515": ("В Киеве задержан боевик ВСУ за незаконную продажу оружия",
             "Военный контекст: подтверждено ли задержание; успех с позитивным итогом или нейтральная военная сводка (v4 §5)"),
    "1982": ("Россиянин, желавший защитить женщину, выслушал приговор",
             "Исход приговора (оправдательный/обвинительный), обстоятельства; позитивный или негативный итог для участников"),
    "749":  ("В Москве задержан мужчина, предположительно устроивший стрельбу из окна",
             "Подтверждена ли стрельба/вина, есть ли пострадавшие; задержание как позитивный итог (предотвращение угрозы) или событие негативное"),
    "2772": ("Во Франции задержаны трое человек из окружения стрелявшего под Парижем",
             "Контекст теракта/стрельбы, подтверждение причастности; позитивный итог (задержание) или негативный (теракт)"),
    "2603": ("Житель Кубани задержан за подготовку подрыва объекта Минобороны",
             "Предотвращён ли теракт (позитив), подтверждена ли подготовка; или сообщение нейтральное/негативное"),
    "2245": ("Полицейские в Бурятии ликвидировали медведя, пробравшегося к кафе",
             "Была ли угроза людям, меры безопасности; гибель животного — смешанный/нейтральный исход"),
    "1131": ("В Ленинградской области ликвидированы три волка, напавших на собак",
             "Была ли угроза, меры безопасности; гибель животных — смешанный/нейтральный исход"),
}

ORDER = ["1573", "2201", "2226", "2567", "1515", "1982", "749", "2772", "2603", "2245", "1131"]


def load(p):
    with open(p, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main():
    raw = {r["article_id"]: r for r in load(PROC.parent / "raw/moodnews_export.csv")}
    cols = ["article_id", "title", "full_text", "source", "published_at",
            "event_description", "context_needed", "manual_v4_label",
            "annotator_comment", "review_status"]
    rows, with_text = [], 0
    for aid in ORDER:
        r = raw[aid]
        body = (r.get("content") or r.get("summary") or "").strip()
        if body:
            with_text += 1
        ev, ctx = META[aid]
        rows.append({
            "article_id": aid, "title": r["title"],
            "full_text": body,  # пусто, если title_only
            "source": r.get("source", ""), "published_at": r.get("published_at", ""),
            "event_description": ev, "context_needed": ctx,
            "manual_v4_label": "", "annotator_comment": "",
            "review_status": "pending_human_review",
        })

    with open(PROC / "stage23_2_human_review.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)

    print("rows:", len(rows))
    print("with full_text:", with_text, "| title_only:", len(rows) - with_text)
    print("manual_v4_label empty:", all(r["manual_v4_label"] == "" for r in rows))
    print("annotator_comment empty:", all(r["annotator_comment"] == "" for r in rows))
    print("review_status all pending_human_review:", all(r["review_status"] == "pending_human_review" for r in rows))
    print("out:", (PROC / "stage23_2_human_review.csv").relative_to(ROOT))


if __name__ == "__main__":
    main()