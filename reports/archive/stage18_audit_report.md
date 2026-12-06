# Stage 18 — Итоговый отчёт: аудит качества датасета MoodNews и инструкция v4

**Дата:** 2026-12-06
**Цель:** объяснить низкую согласованность (61%, alpha ≈ 0.39), найти систематические проблемы разметки, подготовить инструкцию v4. **Обучение не запускалось, метки не изменялись.**

---

## 1. Изученные файлы

**Существуют и изучены:**
- `data/processed/moodnews_manual_dataset_v1.csv` (500)
- `data/processed/stage12_manual_labeling.csv` (300)
- `data/processed/stage15_manual_labeling.csv` (200)
- `data/processed/stage17_second_annotator.csv` (100, заполнен)
- `data/processed/stage17_disagreements.csv` (39, resolved)
- `data/reports/stage17_inter_annotator_agreement.md`, `stage17_training_report.md`, `stage17_comparison_report.md`
- `scripts/manual_labeling_instructions_v3.md` (+ v2, stage15)
- `models/rubert-news-sentiment-stage14/`, `models/rubert-news-sentiment-stage17/`
- скрипты обучения/оценки/разбиения, split-файлы, JSON-метрики

**Отсутствует:** `data/processed/stage15_manual_labeling_filled.csv` (использован `stage15_manual_labeling.csv`).

## 2. Статистика датасета (500)

| Параметр | Значение |
|----------|----------|
| Всего | 500 |
| Классы | positive 103 (20.6%) / negative 185 (37.0%) / neutral 212 (42.4%) |
| label_origin | first_annotator 461 / adjudicated 39 |
| origin_set | stage12 300 / stage15 200 |
| Источники | RIA 189 / Lenta 161 / RBC 150 |
| Текст | title_only 350 / full_text 150 |
| Темы | спорт 61; остальные 47–51 |
| Уникальные тексты / article_id | 500 / 500 |
| Уникальные события (group_id) | 498 (1 группа из 3 статей: a8d41c0f) |
| Пропуски / некорректные метки / дубликаты | 0 / 0 / 0 |

**Различие Stage 12 vs Stage 15 (ключевое):**
- Stage 12: pos 25.0% / neg 27.7% / neu 47.3% (сбалансировано, neutral-heavy).
- Stage 15: pos 14.0% / neg **51.0%** / neu 35.0% (сильный перекос в negative из-за приоритизации aux-negative при отборе).

Этот перекос — одна из причин низкой согласованности и проблем модели: Stage 15-подобные статьи (много negative) плохо согласуются с оригинальными метками Stage 12.

## 3. Аудит 103 positive (`stage18_positive_audit.csv`)

| Рекомендация | Кол-во |
|--------------|-------:|
| positive (подтверждено) | 41 |
| **neutral** | **60** |
| negative | 1 (1676 — продление ареста) |
| uncertain | 1 (1937 — рост тарифов vs снижение рисков) |
| **Требуют проверки человеком** | **73** |

**Типы проблем (issue_type):** informational 21, elections 14, statement 12, sports_win 16, rescue 9, justice 5, military 5, health_treatment 5, announcement 3, health_info 2, economic_info 2, mixed 2, incident_resolution 2, achievement/legal/denial/duplicate_event по 1, mislabeled 1.

**Главный вывод:** **58% positive-меток (60/103) — это информационные/выборные/заявленческие записи, которые по v4 должны быть `neutral`.** Класс positive «загрязнён» нейтральными примерами → низкий positive F1 модели (recall 0.18–0.25). Это главная причина слабого positive.

## 4. Причины низкой согласованности (39 расхождений)

**По причинам** (`stage18_disagreement_causes.json`):
другие 11, политические заявления 9, выборы и явка 5, военные сводки 4, предупреждения о здоровье 3, экономические прогнозы 3, смешанные 2, спортивные 1, потенциальные угрозы 1.

**Путаемые классы (1-й → 2-й):**
- negative → neutral: **17** (самое частое)
- positive → neutral: 8
- neutral → positive: 7
- neutral → negative: 4
- negative → positive: 2, positive → negative: 1

**Систематические причины:**
1. **Разный порог «реализованного последствия»**: 2-й аннотатор строже, 25/39 — «1-й pos/neg, 2-й neutral». 1-й ставил метку на заявление/анонс/предупреждение, 2-й требовал наступившего результата.
2. **Выборы/явка** — 2-й ставил positive на явку (705, 374, 803, 535), 1-й — neutral.
3. **Предупреждения о здоровье** (127, 1974, 367) — 1-й neutral, 2-й negative.
4. **Военные сводки** (1928, 1973, 291) — перспектива/прогноз трактуются по-разному.
5. **Оценочные заявления политиков** (1736, 2486, 1037, 1567) — 1-й negative, 2-й neutral.
6. **Информационные/ретроспективные** (1109, 366, 1631) — 1-й positive, 2-й neutral.

**Формулировки v3, создававшие неоднозначность:** отсутствие чёткого правила «информационное сообщение → neutral»; отсутствие правила «предупреждение о риске → neutral»; отсутствие правила «реализованное последствие»; неоднозначность военных сводок и смешанных событий.

## 5. Основные изменения инструкции v4 (`manual_labeling_instructions_v4.md`)

1. **Главный принцип вперёд:** pos/neg — только при **наступившем** результате; заявление/прогноз/анонс/статистика/предупреждение → neutral.
2. Новые разделы: политические заявления, выборы и явка, военные новости, предупреждения о здоровье, прогнозы/потенциальные угрозы, спортивные результаты, смешанные события.
3. Когда использовать полный текст; когда neutral; когда uncertain/needs_context.
4. **≥15 реальных примеров** из датасета с объяснениями (включая 60 «neutral»-кандидатов и 1 negative).
5. Чек-лист перед меткой.
6. **Не категорично:** явно оговорено, что нельзя сводить к «любая победа — positive» / «любое заявление — neutral»; контекст и последствия обязательны.

## 6. Проблемы воспроизводимости

**Воспроизводимо полностью:**
- Скрипты: `train_stage14.py`, `train_stage17.py`, `evaluate_stage14.py`, `evaluate_stage17.py`, `prepare_stage14.py`, `prepare_stage17_split.py`, `build_stage17_dataset.py`, `analyze_stage17_agreement.py` — все на месте.
- Модели: `models/rubert-news-sentiment-stage14/` (config, model.safetensors, args.json, result.json, test_metrics.json, history.json, classes.json) и `stage17/` (config, model.safetensors, result.json, history.json, classes.json).
- Split-файлы Stage 14/17, JSON-метрики — на месте.
- Seed 42 зафиксирован; базовая модель `cointegrated/rubert-tiny2` в локальном кэше HF (без скачивания).

**Мелкие замечания:**
- В `stage17/` нет `args.json` (в `stage14/` есть), но конфиг есть в `result.json`.
- Детерминизм ограничен версиями torch/transformers/transformers и GPU, но seed фиксирован → результаты воспроизводимы на том же окружении.

**Вывод:** результаты Stage 17 можно полностью воспроизвести из артефактов.

## 7. План Stage 19 и Stage 20 (`stage18_next_steps.md`)

- **Stage 19:** перепроверка 73 positive + 39 adjudicated по v4; сбор **50–60 новых positive** (обоснование: ~41 clean → цель ~100, дефицит ~50–60; в корпусе aux-positive=0, искать по содержанию + ручная разметка); слепая проверка 2-м аннотатором (целевая alpha ≥ 0.667); формирование единого эталонного теста **80–100** статей с adjudicated-метками.
- **Stage 20:** обучение v3 на очищенном сбалансированном датасете; оценка Stage 14/17/v3 на **едином** тесте; сравнение по **macro F1**.
- Дедуп/без утечек: по article_id + норм. заголовку + text + group_id (не разрывать события); test не для тюнинга.

## 8. Подтверждение неизменности

- `manual_label` в существующих CSV — **не изменён**.
- `adjudicated_label` — **не изменён**.
- Исходные датасеты, Stage 14/17, production-модель — **не тронуты**.
- backend/frontend/БД, `SENTIMENT_CLASSIFIER` — **не изменены**.
- Зависимости не устанавливались, commit не делался, обучение не запускалось.
- Созданы только новые файлы: отчёты Stage 18, инструкция v4, аудит-positive CSV, скрипты аудита.

**Остановились. Stage 19 не начинаем.**