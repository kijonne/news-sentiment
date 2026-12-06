"""Stage 18 (Section 3) — аудит 103 positive-записей MoodNews.

Создаёт data/reports/stage18_positive_audit.csv с рекомендациями (НЕ меняя метки).
Каждая запись: article_id, title, current_label, audit_suggestion, issue_type,
audit_comment, requires_human_review.
"""

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data/processed"
REP = ROOT / "data/reports"

# id -> (audit_suggestion, issue_type, audit_comment, requires_human_review)
D = {
    # --- явно положительные (спасение/победа/лечение) ---
    "63": ("positive", "justice", "Выиграла суд по клевете — восстановление справедливости", False),
    "1289": ("positive", "rescue", "Нашли живой — положительный исход", False),
    "1695": ("positive", "rescue", "Спасли животное", False),
    "1726": ("positive", "rescue", "Ребёнок найден живым", False),
    "551": ("positive", "rescue", "Спасли женщин при атаке", False),
    "946": ("positive", "rescue", "Спасли пенсионерку", False),
    "947": ("positive", "rescue", "Спасли более ста человек", False),
    "1916": ("positive", "rescue", "Врачи спасли подростка", False),
    "1270": ("positive", "rescue", "Врачи спасли обожжённого", False),
    "1530": ("positive", "rescue", "Спасли подростка с осколком", False),
    "1006": ("positive", "health_treatment", "Новый метод лечения — положительный результат", False),
    "979": ("positive", "health_treatment", "Пенсионер снова ходит — улучшение", False),
    "1649": ("positive", "health_treatment", "Прототип вакцины от рака — разработка", False),
    "1381": ("positive", "health_treatment", "Поставки вакцины от ВПЧ — доступность лечения", False),
    "1162": ("positive", "health_treatment", "Вакцина поступает в больницы", False),
    "1688": ("positive", "justice", "Суд ЕС отменил санкции — положительный исход для лица", True),
    "202": ("positive", "justice", "Установлены личности террористов — успех правоохранителей", True),
    "1795": ("positive", "justice", "Пилот по удалению мошенников — защита людей (adjudicated)", False),
    "2139": ("positive", "justice", "Задержан организатор налоговой схемы — успех", True),
    # --- спорт (победы) ---
    "2144": ("positive", "sports_win", "Победа и лидерство в таблице", False),
    "2710": ("positive", "sports_win", "Победа, прервана серия без побед", False),
    "353": ("positive", "sports_win", "Победа нокаутом на UFC", False),
    "347": ("positive", "sports_win", "Третий подряд титул ATP", False),
    "582": ("positive", "sports_win", "Победа и первое место в АПЛ", False),
    "597": ("positive", "sports_win", "Прервана победная серия соперника", False),
    "1455": ("positive", "sports_win", "Победа в матче", False),
    "1466": ("positive", "sports_win", "Золото с рекордом", False),
    "822": ("positive", "sports_win", "Впервые выигран Суперкубок", False),
    "2160": ("positive", "sports_win", "Победа на этапе Гран-при", False),
    "2177": ("positive", "sports_win", "Победа на этапе Гран-при", False),
    "2204": ("positive", "sports_win", "Первое золото ЧЕ", False),
    "2741": ("positive", "sports_win", "Победа в короткой программе", False),
    "1888": ("positive", "sports_win", "Уверенная победа теннисиста", False),
    "2043": ("positive", "sports_win", "Выход в четвертьфинал (прогресс)", True),
    "436": ("positive", "sports_win", "Выигрыш ставки — положительный исход, но тривиально", True),
    "933": ("positive", "achievement", "Личное достижение (мисс Италия) — borderline", True),
    # --- выборы/информационные/заявления → neutral ---
    "478": ("neutral", "informational", "Акция протеста — информационное сообщение", True),
    "51": ("neutral", "informational", "Врач сравнила чай — информационное сравнение", True),
    "1630": ("neutral", "informational", "Открытие форума — анонс/факт", True),
    "111": ("neutral", "informational", "Находка древних ракообразных — информационное", True),
    "1062": ("neutral", "informational", "Регистрация бренда — информационное", True),
    "1872": ("neutral", "informational", "Запуск спутников — информационное", True),
    "531": ("neutral", "health_info", "Предупреждение о рисках — информационное, не событие", True),
    "1017": ("neutral", "statement", "Заявление о готовности — намерение, не результат", True),
    "871": ("neutral", "statement", "Благодарность — заявление", True),
    "237": ("neutral", "informational", "Запросы на открытие домов — информационное", True),
    "1777": ("neutral", "statement", "Заявление об открытости к диалогу", True),
    "685": ("neutral", "elections", "Явка — информационное сообщение", True),
    "1525": ("neutral", "informational", "Рождение альпаки — информационное/нейтральное", True),
    "709": ("neutral", "elections", "Заявление о неудаче срыва выборов", True),
    "248": ("neutral", "statement", "Предложение по зерну — намерение", True),
    "1596": ("neutral", "statement", "Заявление о фестивале — оценочное высказывание", True),
    "1166": ("neutral", "informational", "Анонс тура — анонс", True),
    "2761": ("neutral", "informational", "Отмена ограничений — информационное", True),
    "1776": ("neutral", "statement", "Заявление об открытости (adjudicated positive — оспаривается)", True),
    "1149": ("neutral", "informational", "Регистрация товарного знака", True),
    "310": ("neutral", "elections", "Заявление наблюдателя об открытости", True),
    "544": ("neutral", "elections", "Заявление о малом числе жалоб", True),
    "863": ("neutral", "elections", "Заявление наблюдателя о вовлечённости", True),
    "2705": ("neutral", "economic_info", "Рост поставок топлива — информационное/экономическое", True),
    "1594": ("neutral", "informational", "Фестиваль собрал 50 тыс. — информационное", True),
    "432": ("neutral", "elections", "Заявление наблюдателя", True),
    "2628": ("neutral", "health_info", "Почему важно привиться — информационное", True),
    "308": ("neutral", "elections", "Не выявили нарушений — заявление", True),
    "1707": ("neutral", "informational", "Присвоение статуса — информационное", True),
    "1787": ("neutral", "economic_info", "Сокращение дропперских счетов — информационное", True),
    "1040": ("neutral", "denial", "Опровержение — информационное", True),
    "1106": ("neutral", "statement", "Оценочное высказывание («джекпот»)", True),
    "1009": ("neutral", "statement", "Призыв смягчить санкции — намерение", True),
    "1098": ("neutral", "announcement", "Доклад о медчемоданчике — анонс", True),
    "366": ("neutral", "informational", "Ретроспектива о Каннах — информационное (adjudicated positive — оспаривается)", True),
    "1635": ("neutral", "statement", "Заявление о штатной работе", True),
    "932": ("neutral", "statement", "Заявление Кремля о необходимости снять санкции", True),
    "964": ("neutral", "informational", "Новый вид пингвинов — информационное", True),
    "581": ("neutral", "elections", "Явка превысила показатели — информационное", True),
    "650": ("neutral", "elections", "Рекордная явка — информационное", True),
    "837": ("neutral", "elections", "Лидирует на выборах — информационное", True),
    "1359": ("neutral", "statement", "Выражение уверенности — заявление", True),
    "872": ("neutral", "elections", "Заявление о нереализованных призывах", True),
    "1355": ("neutral", "elections", "Результат выборов — информационное", True),
    "1002": ("neutral", "announcement", "Рассказал о создании — анонс", True),
    "91": ("neutral", "informational", "Связь потребления алкоголя — информационное", True),
    "807": ("neutral", "elections", "Заявление об успешном завершении выборов", True),
    "972": ("neutral", "informational", "Тренировка пожарного — информационное", True),
    "756": ("neutral", "military", "Заявление о провале срыва выборов — военное/информационное", True),
    "1247": ("neutral", "informational", "Находка сырья для вакцин — информационное", True),
    "1115": ("neutral", "informational", "Завершение реновации — информационное", True),
    "2171": ("neutral", "informational", "Штатная работа сервиса — информационное", True),
    "1555": ("neutral", "statement", "Благодарность — заявление", True),
    "986": ("neutral", "announcement", "Анонс роботов — анонс", True),
    "2371": ("neutral", "informational", "Победители турнира — информационное", True),
    "945": ("neutral", "incident_resolution", "Ликвидация горения — разрешение инцидента, borderline", True),
    "1120": ("neutral", "incident_resolution", "Ликвидация горения — разрешение инцидента", True),
    "276": ("neutral", "elections", "Аннулирование вброшенных бюллетеней — информационное", True),
    "1661": ("neutral", "mixed", "Посмертная награда — смешанное (гибель + признание)", True),
    "1553": ("neutral", "duplicate_event", "То же событие, что 1661 (посмертная награда)", True),
    "1595": ("positive", "legal", "Избежал суда — положительный исход для лица, borderline", True),
    # --- military → positive, но требует контекста ---
    "2584": ("positive", "military", "Военный успех (взятие района) — зависит от перспективы", True),
    "309": ("positive", "military", "Успешный перехват ракеты — военная сводка", True),
    "688": ("positive", "military", "Уничтожены все ракеты — военная сводка", True),
    "690": ("positive", "military", "Сбито 1951 БПЛА — военная сводка", True),
    # --- неверная метка / смешанное / контекст ---
    "1676": ("negative", "mislabeled", "Продление ареста — негативное/нейтральное, не positive", True),
    "1937": ("uncertain", "mixed", "Рост тарифов (neg) vs снижение рисков (pos) — требует решения", True),
}


def main():
    v1 = list(csv.DictReader(open(PROC / "moodnews_manual_dataset_v1.csv", encoding="utf-8")))
    pos = [r for r in v1 if r["manual_label"] == "positive"]
    assert len(pos) == 103, len(pos)

    out_cols = ["article_id", "title", "current_label", "audit_suggestion",
                "issue_type", "audit_comment", "requires_human_review"]
    rows = []
    for r in pos:
        aid = r["article_id"]
        sug, issue, comment, review = D.get(aid, ("positive", "correct", "Корректный positive", False))
        rows.append({
            "article_id": aid, "title": r["title"], "current_label": "positive",
            "audit_suggestion": sug, "issue_type": issue,
            "audit_comment": comment,
            "requires_human_review": "true" if review else "false",
        })

    with open(REP / "stage18_positive_audit.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=out_cols)
        w.writeheader()
        w.writerows(rows)

    from collections import Counter
    print("Всего positive:", len(rows))
    print("audit_suggestion:", dict(Counter(r["audit_suggestion"] for r in rows)))
    print("issue_type:", dict(Counter(r["issue_type"] for r in rows)))
    print("requires_human_review=true:", sum(1 for r in rows if r["requires_human_review"] == "true"))
    # ids not in D (defaulted correct)
    missing = [r["article_id"] for r in pos if r["article_id"] not in D]
    print("ids без явного решения (default correct):", missing)


if __name__ == "__main__":
    main()