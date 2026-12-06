# Stage 19 — Phase 1: Аудит исходного состояния

**Дата:** 2026-12-06
**Цель:** зафиксировать фактическое состояние данных перед подготовкой материалов для человека. **Файлы не изменялись.**

---

## 1. Фактическое состояние файлов

| Файл | Строк | Состояние |
|------|------:|-----------|
| `data/processed/moodnews_manual_dataset_v1.csv` | 500 | целостный |
| `data/processed/stage12_manual_labeling.csv` | 300 | 77/84/139 (pos/neg/neu) |
| `data/processed/stage15_manual_labeling.csv` | 200 | 32/107/61 |
| `data/processed/stage17_second_annotator.csv` | 100 | заполнен 2-м аннотатором |
| `data/processed/stage17_disagreements.csv` | 39 | все `resolved` |
| `data/reports/stage18_positive_audit.csv` | 103 | аудит positive |

> `stage15_manual_labeling_filled.csv` отсутствует; фактический Stage 15 — `stage15_manual_labeling.csv`.

## 2. Количество записей и распределение меток

**Dataset v1 (500):** positive 103 (20.6%) / negative 185 (37.0%) / neutral 212 (42.4%).
- label_origin: first_annotator 461 / adjudicated 39.
- origin_set: stage12 300 / stage15 200.

**Stage 12 vs Stage 15:**
- Stage 12: 25.0% / 27.7% / 47.3% (сбалансирован).
- Stage 15: 14.0% / **51.0%** / 35.0% (перекос в negative).

## 3. Соответствие v1 исходным Stage 12 и Stage 15

- `v1.article_id` == `stage12.article_id ∪ stage15.article_id`: **True** (500 = 300 + 200, без пересечений).
- Метки не-adjudicated: **0 расхождений** между v1 и исходными Stage 12/15.
- Метки adjudicated: **0 расхождений** между v1 и решениями из `stage17_disagreements.csv`.

**Вывод:** v1 корректно построен из Stage 12 + Stage 15 с учётом adjudication.

## 4. Состояние 39 adjudicated-записей

- Все 39 — `adjudication_status=resolved`.
- Распределение adjudicated_label: neutral 23 / negative 13 / positive 3.
- Исходные метки обоих аннотаторов сохранены в файле.
- 3 записи adjudicated в positive: 1776, 1795, 366.

## 5. Состояние 73 positive-записей из аудита

- `stage18_positive_audit.csv`: 103 строк = все positive v1.
- `requires_human_review=true`: **73**; `not_required`: **30**.
- Рекомендации: positive 41 / neutral 60 / negative 1 / uncertain 1.

## 6. Пересечения между группами

| Пересечение | Кол-во | article_id |
|-------------|-------:|-----------|
| adjudicated ∩ positive-review73 | 2 | 1776, 366 |
| adjudicated, ставшие positive в v1 | 3 | 1776, 1795, 366 |
| positive-review73 ∩ not_required | 0 | — |

**Важно:** 1776 и 366 входят одновременно в 73 на перепроверку positive И в 39 adjudicated. При заполнении человеком нужно согласовать оба файла (не дублировать противоречивые решения).

## 7. Сохранённые test-наборы

| Набор | Строк | Поля | Пересечение с v1 |
|-------|------:|------|-----------------:|
| `stage14_test.csv` | 45 | article_id, title, label | 45 (подмножество v1) |
| `stage17_test.csv` | 60 | полный набор + manual_label, origin_set, label_origin, group_id | 60 (подмножество v1) |

- stage14_test ∩ stage17_test: **0** (не пересекаются).
- Оба теста — подмножества v1 (Stage 12 и Stage 15 соответственно).
- Stage 14 test использует поле `label` (оригинальные метки 1-го аннотатора), Stage 17 test — `manual_label` (adjudicated-метки).

## 8. Выводы Phase 1

1. Данные целостны, v1 корректно соответствует Stage 12 + Stage 15.
2. 39 adjudicated и 73 positive-review — валидны, готовы к подготовке файлов перепроверки.
3. Пересечение 1776/366 требует согласования при заполнении.
4. Stage 14 test (45) и Stage 17 test (60) сохранены, не пересекаются, оба — подмножества v1.
5. Ключевые проблемы (перекос Stage 15, загрязнение positive, низкая alpha) подтверждены.

**Файлы не изменялись. Переходим к подготовке материалов (Phase 2–4).**