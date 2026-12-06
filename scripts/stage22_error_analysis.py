"""Stage 22 — аудит всех 90 записей независимого test.

Выход: data/reports/stage22_test_error_analysis.csv
Поля: article_id, title, true_label, pred_label, correct, confidence, source,
      topic, text_source, has_context, category, v4_assessment, note.
Метки НЕ изменяются. Категории присваиваются только для ошибок (34).
"""

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data/processed"
REP = ROOT / "data/reports"

# article_id -> (category, v4_assessment, note)  — только для 34 ошибок
ERR = {
    "1036": ("model_over_negative", "neutral_v4_correct", "Пожар в ТЦ — упоминание ЧС, но событие neutral; модель пере-негатив"),
    "1189": ("label_mismatch_pre_v4", "neutral_v4_correct", "Заявление Трампа — намерение; v4=neutral, метка теста neg (до-v4)"),
    "1258": ("model_over_positive", "neutral_v4_correct", "Флофф о наряде Брэда Питта — модель пере-позитив"),
    "1302": ("tone_vs_event", "neutral_or_negative_debatable", "Запрет полётов — негативный тон; v4 на грани neutral/neg"),
    "14":   ("label_mismatch_pre_v4", "neutral_v4_correct", "Призыв США — заявление; v4=neutral, метка теста neg"),
    "143":  ("tone_vs_event", "neutral_v4_correct", "Негативный анекдот — тон публикации, событие neutral"),
    "1464": ("model_over_negative", "neutral_v4_correct", "Отрицание стрельбы — упоминание 'стрельба' вызвало neg"),
    "1481": ("label_mismatch_pre_v4", "neutral_v4_correct", "Заявление о мировом соглашении — v4=neutral"),
    "1518": ("model_over_negative", "neutral_v4_correct", "Причина пожара — модель пере-негатив"),
    "1580": ("model_over_negative", "neutral_v4_correct", "Предупреждение врача — informational, v4=neutral"),
    "16":   ("model_over_negative", "neutral_v4_correct", "'Испугались' — эмоция публикации, событие neutral"),
    "1689": ("ambiguous_mixed", "neutral_debatable", "Охлаждение к бургерам — смешанный/неоднозначный сигнал"),
    "1725": ("model_over_negative", "neutral_v4_correct", "Предупреждение о 'катастрофе' — модель пере-негатив"),
    "1855": ("ambiguous_context", "neutral_v4_correct", "WSJ об 'оружии' Ирана — геополитика, v4=neutral"),
    "1997": ("ambiguous_context", "neutral_or_positive_debatable", "Успехи группировки — военный контекст, неоднозначно"),
    "2120": ("model_over_negative", "neutral_v4_correct", "Предупреждение об икре — informational, v4=neutral"),
    "2458": ("tone_vs_event", "negative_or_neutral_debatable", "Roche приостановила инвестиции — негативный тон"),
    "2482": ("model_over_negative", "neutral_v4_correct", "Предупреждение об удлинителях — v4=neutral"),
    "2492": ("positive_context_missed", "positive_v4_correct", "Задержан стрелок — успех правоохранителей, v4=positive"),
    "2752": ("positive_context_missed", "positive_v4_correct", "Задержан организатор — успех, v4=positive"),
    "2760": ("label_mismatch_pre_v4", "neutral_v4_correct", "Как подготовиться к прививке — info, v4=neutral"),
    "2765": ("tone_vs_event", "negative_or_neutral_debatable", "Слезоточивый газ при разгоне — негативное событие"),
    "2771": ("model_over_negative", "neutral_v4_correct", "Обломки ракет НАТО — военный контекст, v4=neutral"),
    "340":  ("label_mismatch_pre_v4", "neutral_or_negative_debatable", "Отмена концерта — негативно для артиста"),
    "466":  ("label_mismatch_pre_v4", "neutral_v4_correct", "Закрылись участки — рутинное событие, v4=neutral"),
    "470":  ("model_over_negative", "neutral_v4_correct", "Оценка последствий удара — военный контекст, v4=neutral"),
    "506":  ("model_over_positive", "negative_v4_correct", "Пропуск старта из-за рейса — негатив, модель пере-позитив"),
    "527":  ("label_mismatch_pre_v4", "neutral_v4_correct", "Явка на выборах — v4=neutral, метка теста pos (до-v4)"),
    "673":  ("label_mismatch_pre_v4", "neutral_v4_correct", "Явка на выборах — v4=neutral, метка теста pos (до-v4)"),
    "759":  ("label_mismatch_pre_v4", "neutral_v4_correct", "Активность на выборах — v4=neutral, метка теста pos"),
    "8":    ("tone_vs_event", "neutral_v4_correct", "Ничья ЦСКА — не негатив; v4=neutral, модель pos"),
    "92":   ("positive_context_missed", "positive_v4_correct", "Награждение врачей — позитив, модель neutral"),
    "948":  ("positive_context_missed", "positive_v4_correct", "Выписали отравившихся — благополучный исход, v4=positive"),
    "973":  ("tone_vs_event", "negative_or_neutral_debatable", "Туристы пропали — негативное событие"),
}

# article_id -> (v4_assessment, note) — для 12 истинных positive
POS = {
    "2729": ("positive_v4_correct", "Спорт-успех (Медведев в финале) — модель верно pos"),
    "527":  ("neutral_v4_correct_label_questionable", "Явка на выборах — метка pos сомнительна по v4"),
    "673":  ("neutral_v4_correct_label_questionable", "Явка на выборах — метка pos сомнительна по v4"),
    "759":  ("neutral_v4_correct_label_questionable", "Активность на выборах — метка pos сомнительна по v4"),
    "2760": ("neutral_v4_correct_label_questionable", "Инфо о прививке — метка pos сомнительна по v4"),
    "92":   ("positive_v4_correct", "Награждение врачей — позитив, модель пропустила"),
    "948":  ("positive_v4_correct", "Выписка отравившихся — позитив, модель пропустила"),
    "2492": ("positive_v4_correct", "Задержание стрелка — позитив, модель пропустила"),
    "2752": ("positive_v4_correct", "Задержание организатора — позитив, модель пропустила"),
    "1689": ("neutral_debatable_label_questionable", "Охлаждение к бургерам — метка pos сомнительна"),
    "1855": ("neutral_v4_correct_label_questionable", "WSJ об Иране — метка pos сомнительна по v4"),
    "1997": ("neutral_or_positive_debatable", "Военные успехи — неоднозначно"),
}


def main():
    rows = list(csv.DictReader(open(PROC / "stage22_test_predictions.csv", encoding="utf-8")))
    cols = ["article_id", "title", "true_label", "pred_label", "correct", "confidence",
            "source", "topic", "text_source", "has_context", "category", "v4_assessment", "note"]
    out = []
    for r in rows:
        aid = r["article_id"]
        correct = r["true_label"] == r["pred_label"]
        if aid in ERR:
            cat, v4, note = ERR[aid]
        elif aid in POS:
            v4, note = POS[aid]
            cat = "" if correct else "positive_missed"
        else:
            cat, v4, note = "", "", ""
        out.append({
            "article_id": aid, "title": r["title"],
            "true_label": r["true_label"], "pred_label": r["pred_label"],
            "correct": str(correct).lower(), "confidence": r["confidence"],
            "source": r["source"], "topic": r["topic"],
            "text_source": r["text_source"],
            "has_context": "yes" if r["text_source"] == "full_text" else "no",
            "category": cat, "v4_assessment": v4, "note": note,
        })

    with open(REP / "stage22_test_error_analysis.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(out)

    from collections import Counter
    print("rows:", len(out))
    print("errors:", sum(1 for x in out if x["correct"] == "false"))
    print("category dist (errors):", dict(Counter(x["category"] for x in out if x["correct"] == "false")))
    print("v4 label questionable among 12 pos:",
          sum(1 for a in POS if "questionable" in POS[a][0]))


if __name__ == "__main__":
    main()