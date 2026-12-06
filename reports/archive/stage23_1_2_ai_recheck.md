# Stage 23.1.2-C — Отчёт: диагностический тест с AI-предразметкой

**Дата:** 2026-12-06
**Итоговый CSV:** `data/processed/stage23_test_v4_ai_labeled.csv` (90 записей).
**Режим:** диагностический. Обучение не запускалось, commit не делался.

---

## ⚠️ Статус меток: AI, НЕ human

- Разметка `v4_manual_label` выполнена **AI (автоматически)** и **НЕ прошла человеческую проверку**.
- Эти метки **нельзя** считать human labels, gold labels или независимой human evaluation.
- Основание для сомнений в человеческом происхождении исходного annot-файла:
  - битая строка `article_id=''` была заполнена (`negative`) вопреки инструкции;
  - скорость заполнения annot-файла — **~137 сек на 90 записей (~1.5 сек/запись)**, что несовместимо с внимательной ручной v4-разметкой;
  - `annotator_comment` пуст у всех, `review_status` не переведён в проверенный.
- Поэтому метки зафиксированы с `label_origin=v4_ai_recheck` (не `v4_recheck`).

## 1. Что создано

| Файл | Назначение |
|------|-----------|
| `data/processed/stage23_test_v4_ai_labeled.csv` | Диагностический тест: 90 валидных записей с AI-меткой `v4_manual_label` |
| `scripts/build_stage23_ai_labeled.py` | Скрипт сборки (только для воспроизводимости) |

### Столбцы
`article_id, title, text, text_source, source, published_at, topic, url, group_id, manual_label, previous_manual_label, v4_manual_label, label_origin, review_status`

- `manual_label` — **исходная метка Stage 21, не изменена**.
- `previous_manual_label` — копия исходной (не изменена).
- `v4_manual_label` — **AI-предразметка** (positive/negative/neutral).
- `label_origin` = `v4_ai_recheck` у всех 90.
- `review_status` = `ai_recheck_diagnostic`.

## 2. Распределение классов

| Класс | AI v4 (90) | Исходное (90) | Δ |
|-------|-----------:|--------------:|---:|
| neutral | 64 | 52 | +12 |
| negative | 24 | 26 | −2 |
| positive | 2 | 12 | −10 |

Сдвиг ожидаем: AI-простановка строго по v4 переводит выборы/заявления/инфо в `neutral`, из-за чего `positive` резко падает (12 → 2). Это **не** оценка качества модели и **не** human-разметка.

## 3. Результаты проверок

| Проверка | Результат |
|----------|-----------|
| Ровно 90 записей | ✅ 90 |
| 90 уникальных непустых `article_id` | ✅ |
| 90 валидных меток (positive/negative/neutral) | ✅ |
| 0 пустых `v4_manual_label` | ✅ |
| 0 дубликатов | ✅ |
| Полное соответствие исходному Stage 21 test (90/90 по `article_id`) | ✅ |
| Битая строка `article_id=''` отсутствует | ✅ (1 пропущена при сборке) |
| `label_origin=v4_ai_recheck` у всех | ✅ |
| Исходный `manual_label` не изменён | ✅ |

## 4. Назначение файла

**Только для диагностической оценки** (например, чтобы посмотреть, как меняются метрики Stage 21 при v4-строгой AI-разметке, и оценить масштаб расхождения train↔test). Результаты на этом файле:
- **не** являются независимой human evaluation;
- **не** могут использоваться как gold test;
- **не** подтверждают качество модели в human-смысле.

## 5. Изменённые/созданные файлы

- Создан: `data/processed/stage23_test_v4_ai_labeled.csv`.
- Создан: `scripts/build_stage23_ai_labeled.py`.
- Создан: `data/reports/stage23_1_2_ai_recheck.md` (этот отчёт).
- **Не изменены:** исходный test Stage 21, Stage 22, v1/v2/v3, модели Stage 14/17/21, production, backend, frontend, БД.

## 6. Подтверждение неизменности

- Исходный test `stage20_independent_test.csv`: sha256 `77cfacb8…fa7b30c` — **не изменён**.
- v1 (500) / v2 (534) / v3 (541) — **не изменены**.
- Модели Stage 14/17/21, production, backend/frontend/БД — **не тронуты**.
- Зависимости не устанавливались, commit не делался.

**Файл `stage23_test_v4_ai_labeled.csv` создан как диагностический (AI, `v4_ai_recheck`). Результаты нельзя считать независимой human evaluation.**