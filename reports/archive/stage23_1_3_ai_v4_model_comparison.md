# Stage 23.1.3 — Диагностическая переоценка Stage 14 / Stage 17 / Stage 21 на AI-v4 test

**Дата:** 2026-12-06
**Тест:** `data/processed/stage23_test_v4_ai_labeled.csv` — **90 записей**.
**Целевая метка:** `v4_manual_label` с происхождением **`v4_ai_recheck` (AI, НЕ human)**.
**Режим:** только inference. Обучение не запускалось, веса не менялись.

> ⚠️ Это **диагностическая AI-vs-model оценка**, а **не независимая human evaluation**.
> Все целевые метки — AI-разметка (`v4_ai_recheck`), не gold/human. Выводы о реальном качестве моделей **предварительные**.

---

## 1. Предполётная проверка

| Проверка | Stage 14 | Stage 17 | Stage 21 |
|----------|----------|----------|----------|
| Checkpoint существует | ✅ | ✅ `models/rubert-news-sentiment-stage17` | ✅ |
| Архитектура | BertForSequenceClassification | BertForSequenceClassification | BertForSequenceClassification |
| База | rubert-tiny2 | rubert-tiny2 | rubert-tiny2 |
| label2id | neg0/neu1/pos2 | neg0/neu1/pos2 | neg0/neu1/pos2 |
| Входное поле | `title` | `title` | `title` |
| max_length | 256 | 256 | 256 |
| Preprocessing | tokenize(title, trunc, pad=max) | одинаковый | одинаковый |

Все три модели **совместимы** (одинаковые архитектура, tokenizer, mapping, вход, preprocessing). Сравнение выполнено.

## 2. Результаты (90 записей, target = AI-v4)

Истинное распределение: **negative 24 / neutral 64 / positive 2**.

| Модель | Accuracy | **Macro-F1** | Neg F1 | Neu F1 | Pos F1 | Pred (neg/neu/pos) |
|--------|--:|--:|--:|--:|--:|--|
| Stage 14 | 0.500 | 0.384 | 0.419 | 0.608 | 0.125 | 38/38/14 |
| Stage 17 | 0.556 | **0.483** | 0.444 | 0.642 | 0.364 | 39/42/9 |
| **Stage 21** | **0.611** | 0.480 | 0.385 | **0.721** | 0.333 | 28/58/4 |

### Per-class (P / R / F1)

**Stage 14:** neg 0.342/0.542/0.419 · neu 0.816/0.484/0.608 · pos 0.071/0.500/0.125
**Stage 17:** neg 0.359/0.583/0.444 · neu 0.810/0.531/0.642 · pos 0.222/1.000/0.364
**Stage 21:** neg 0.357/0.417/0.385 · neu 0.759/0.688/0.721 · pos 0.250/0.500/0.333

### Confusion matrices (rows = true neg/neu/pos)

```
Stage 14:            Stage 17:            Stage 21:
[13,  6,  5]         [14,  8,  2]         [10, 13,  1]
[25, 31,  8]         [25, 34,  5]         [18, 44,  2]
[ 0,  1,  1]         [ 0,  0,  2]         [ 0,  1,  1]
```

## 3. Сравнение и анализ

### Кто «лучше»
- **Accuracy:** Stage 21 (0.611) > Stage 17 (0.556) > Stage 14 (0.500).
- **Macro-F1 (главный ориентир):** Stage 17 (0.483) ≈ Stage 21 (0.480) > Stage 14 (0.384). **Явного победителя по macro-F1 нет** — Stage 17 и Stage 21 практически равны.
- **По классам:** Stage 21 лучший по neutral (0.721); Stage 17 лучший по positive (0.364) и negative (0.444); Stage 14 слабейший по всем.

### Positive
- Истинных positive всего **2** → positive F1 **крайне нестабилен** (1–2 примера). Stage 17 нашёл оба (recall 1.0, но precision 0.222 → 9 предсказаний, 7 FP). Stage 21 и 14 — по 1 из 2.
- Все модели **пере-предсказывают positive** (14/9/4 при 2 истинных) → низкая precision. Это артефакт того, что в AI-v4 test почти нет positive, а модели обучены на v3 с 58 positive.

### Negative / Neutral
- Neutral F1 высокий у всех (0.61–0.72), т.к. AI-v4 test на 71% neutral и модели (v3: 300 neutral) хорошо попадают в neutral.
- Negative F1 средний (0.38–0.44); главная путаница — **neutral ↔ negative**: Stage 21 путает 18/64 neutral → negative и 13/24 negative → neutral.

### Частые ошибки
- **neutral → negative** (18–25 случаев у всех) и **negative → neutral** (6–13) — доминирующая пара путаницы.
- **positive → neutral/negative** — positive «теряется» в neutral (у Stage 21: 1 pos→neu, 1 pos→neg).

### Совпадение с Stage 22
- **Частично совпадает:** Stage 21 снова даёт **наибольшую accuracy, но не наибольший macro-F1** (как и в Stage 22). Positive по-прежнему слабый.
- **Отличие:** Stage 14 резко падает по macro-F1 (0.491 на pre-v4 → 0.384 на AI-v4), потому что он агрессивно предсказывает positive (14), а в AI-v4 test positive почти нет → много FP. Это показывает **чувствительность метрик к распределению меток теста**.
- Вывод Stage 22 «проблема в рассинхроне разметки, а не в количестве positive» подтверждается: смена теста на AI-v4 (64 neutral, 2 positive) полностью меняет картину.

### Зависимость от AI-разметки
- AI-v4 систематически строже (neutral 64 vs 52 в оригинале) → выгоднее моделям с neutral-heavy train (Stage 21/17).
- При 2 positive любые выводы о positive — **анекдотические**.
- Ранжирование Stage 14/17/21 может измениться при human-v4 разметке → **не считать окончательным**.

## 4. Артефакты

- `data/processed/stage23_1_3_ai_v4_predictions.csv` — 90 строк: `article_id, v4_manual_label, stage14_prediction, stage14_confidence, stage17_prediction, stage17_confidence, stage21_prediction, stage21_confidence`.
- `data/reports/stage23_1_3_ai_v4_metrics.json` — полные метрики/confusion.
- `scripts/evaluate_stage23_ai_v4.py` — скрипт оценки.

## 5. Ограничения

- Тест = 90 записей; целевые метки — **AI (`v4_ai_recheck`)**, не human.
- Это **диагностическая AI-vs-model** оценка, **не** независимая human evaluation.
- Выводы о реальном качестве моделей **предварительные**.
- Модели не дообучались, веса не менялись; исходные Stage 21 test/Stage 22/v1/v2/v3/production/backend/frontend/БД не тронуты; commit не делался.

## 6. Краткий итог

| Модель | Accuracy | Macro-F1 | Neg F1 | Neu F1 | Pos F1 |
|--------|--:|--:|--:|--:|--:|
| Stage 14 | 0.500 | 0.384 | 0.419 | 0.608 | 0.125 |
| Stage 17 | 0.556 | **0.483** | 0.444 | 0.642 | 0.364 |
| Stage 21 | **0.611** | 0.480 | 0.385 | **0.721** | 0.333 |

**Победителя по macro-F1 нет (Stage 17 ≈ Stage 21). Stage 21 — лучшая accuracy и neutral; Stage 17 — лучший positive. Все выводы предварительные из-за AI-разметки и лишь 2 positive в тесте.**