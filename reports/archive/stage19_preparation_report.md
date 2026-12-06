# Stage 19 — Итоговый отчёт: подготовка к очистке и расширению датасета

**Дата:** 2026-12-06
**Цель:** подготовить материалы для человеческой проверки и финального обучения v3 (Stage 20). **Метки не изменялись, обучение не запускалось, модели/backend/frontend/БД не тронуты.**

---

## 1. Изученные файлы

- `data/processed/moodnews_manual_dataset_v1.csv` (500)
- `data/processed/stage12_manual_labeling.csv` (300)
- `data/processed/stage15_manual_labeling.csv` (200)
- `data/processed/stage17_second_annotator.csv` (100)
- `data/processed/stage17_disagreements.csv` (39)
- `data/reports/stage18_positive_audit.csv` (103), `stage18_audit_report.md`, `stage18_next_steps.md`
- `scripts/manual_labeling_instructions_v4.md`
- отчёты Stage 14/17/18, split-файлы, скрипты обучения/оценки
- `data/raw/moodnews_export.csv` (2706), `data/interim/merged.csv` (2706), `data/processed/manual_labeling.csv` (2706)

## 2. Результаты аудита (Phase 1, `stage19_initial_audit.md`)

- v1 (500) = Stage 12 (300) + Stage 15 (200), **0 расхождений** с исходными метками (non-adjudicated и adjudicated).
- 39 adjudicated — все `resolved` (23 neu / 13 neg / 3 pos).
- 73 positive-review (`requires_human_review=true`) + 30 `not_required` = 103.
- Пересечение: adjudicated ∩ positive-review = **2** (1776, 366).
- Stage 14 test (45) и Stage 17 test (60) — не пересекаются, оба подмножества v1.

## 3. Подготовлено для перепроверки

| Файл | Строк | Статус |
|------|------:|--------|
| `stage19_positive_review.csv` | 103 | 73 `pending` / 30 `not_required`; `human_final_label` пуст |
| `stage19_adjudicated_review.csv` | 39 | все `pending`; `human_final_label` пуст; подсказок нет |

Метки и рекомендации Stage 18 сохранены; итоговые поля оставлены пустыми для человека.

## 4. Кандидаты positive (Phase 4)

- Найдено **35** кандидатов (`stage19_positive_candidates.csv`): **20 solid** + **15 needs_context**.
- 0 пересечений с v1 (id и norm-title), 0 внутренних дублей, 0 пустых текстов.
- 9 full-text с вырожденным `<p>Имя</p>` (заголовок осмыслен).
- **Кандидатам метки не присвоены** — только материал для проверки.

## 5. Требуют дополнительного контекста

- 15 записей `needs_context` (экономика/ЧС/смешанные/пограничные) — требуют решения человека.
- 9 вырожденных full-text — оценивать по заголовку.

## 6. Дубликаты и пересечения

- Кандидаты: 0 дублей, 0 пересечений с v1.
- 1776/366 — пересечение positive-review и adjudicated (согласовать при заполнении).
- Stage 14/17 test — не пересекаются между собой.

## 7. Слепая проверка (Phase 5, `stage19_second_annotator_plan.md`)

- Выборка 100 (сопоставимо с Stage 17), стратифицированный случайный отбор (seed), баланс 30/35/35, ≥30 positive, title+full.
- Слепой файл без меток 1-го аннотатора.
- Метрики: accuracy agreement, confusion matrix, Krippendorff's alpha.
- Критерий **alpha ≥ 0.667** → к Stage 20; иначе доработка v4 + повтор.

## 8. Формирование v2 (Phase 6, `stage19_dataset_plan.md`)

- `moodnews_manual_dataset_v2.csv` после заполнения человеком.
- Приоритет меток: `human_rechecked` > `adjudicated` > `first_annotator`.
- `uncertain`/`needs_context`/`unresolved`/пустые → **исключить** из обучения.
- Сохранить `label_origin`, `origin_set`, `review_status`, `group_id`.
- Дедуп и без утечек; test не для тюнинга.
- Stage 14 test (45) и Stage 17 test (60) — **сохранить раздельно**, не объединять механически (разные версии меток).
- Единый эталонный тест 80–100 (adjudicated по v4).

## 9. План Stage 20 (Phase 7, `stage20_training_plan.md`)

- Сравнение Stage 14 / Stage 17 / v3 на **едином** тесте.
- Главная метрика — **macro F1**; доп.: accuracy, per-class P/R/F1, confusion, распределение, title/full, источники.
- seed 42, class weights, early stopping по val, без тюнинга по test.
- Результаты в `models/rubert-news-sentiment-stage20/`, `data/reports/stage20_*`.

## 10. Что ожидается от человека

1. Заполнить `human_final_label` (+ `human_comment`) в:
   - `data/processed/stage19_positive_review.csv` (73 pending);
   - `data/processed/stage19_adjudicated_review.csv` (39 pending);
   - `data/processed/stage19_positive_candidates.csv` (35 pending; можно исключить/назначить любую метку).
2. Согласовать 1776/366 (positive-review и adjudicated).
3. После заполнения — запустить слепую проверку 2-м аннотатором (Phase 5).
4. Дать явное разрешение на сбор v2 и обучение Stage 20.

## 11. Дефицит positive — честная оценка

**Собрать 50–60 новых чистых positive из текущего корпуса не удалось.** Причина: corpus (2206 неразмеченных) почти исчерпан по positive-сигналу — доминируют выборы (~⅓ корпуса), заявления, негатив. Найдено 35 кандидатов (20 solid). **Не заполняли сомнительными новостями ради количества.**

**Рекомендация:** для добора positive до ~100 использовать внешние источники (новые новости с явным позитивным исходом) либо пересмотреть целевой баланс; альтернатива — принять v2 с ~60–70 positive и компенсировать class weights.

## 12. Подтверждение неизменности

- `manual_label`, `adjudicated_label`, v1, Stage 12/15/17 — **не изменены**.
- Stage 14/17 модели, production — **не тронуты**.
- backend/frontend/БД, `SENTIMENT_CLASSIFIER` — **не изменены**.
- Зависимости не устанавливались, commit не делался, обучение не запускалось.
- Созданы только новые файлы подготовки/планирования/аудита.

**Остановились. Ждём заполнения файлов человеком. Stage 20 не начинаем.**