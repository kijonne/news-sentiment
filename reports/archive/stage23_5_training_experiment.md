# Stage 23.5 — Controlled training experiment (rubert-tiny2) на Split A

**Дата:** 2026-12-06
**Режим:** исследовательский эксперимент. Production НЕ менялся. Независимый test НЕ использовался (ни для обучения, ни для early stopping, ни для выбора конфигурации). v1–v5, Split A, test, backend/frontend/БД не изменены. Commit не делался.

---

## 1. Предварительная проверка

| Проверка | Значение |
|----------|----------|
| Train / Validation | 441 / 110 (= v5, union = 551, overlap 0) ✓ |
| Распределение train | 50 pos / 148 neg / 243 neu ✓ |
| Распределение val | 12 pos / 37 neg / 61 neu ✓ |
| Mapping | negative=0, neutral=1, positive=2 ✓ |
| Поле входа | `title` (как в Stage 21); `text` НЕ смешивается ✓ |
| Preprocessing | tokenizer rubert-tiny2, truncation, padding=max_length=256 ✓ |
| Метки | manual_label; 2139 не изменялся ✓ |
| CUDA | доступна, RTX 5060 Laptop, 8.18 GB ✓ |
| torch / transformers | 2.15.0+cu132 / 5.24.0 (совпадает с Stage 21) ✓ |
| Существующий pipeline | `train_sentiment.py` НЕ подходит (читает `label`/`text`, без class weights/early stopping). Использована база `train_stage21.py` → новый `stage23_5_train_experiments.py` ✓ |

## 2. Конфигурации (единые условия)

Общие: batch 8, max_length 256, epochs≤8, early stopping patience 2, seed 42, macro-F1 — критерий checkpoint, одинаковые train/val, одинаковая предобработка. Без oversampling/дублей/синтетики.

**Формула весов (inverse-frequency, Stage 21):** `w_i = n / (K · cnt_i)`, K=3, n=441.
- A/B: neg 0.9932, neu 0.6049, **pos 2.94**.

**Формула C (sqrt-inverse, умеренное усиление):** `w_i = (1/cnt_i)^0.5`, нормировка к среднему 1.
- C: neg 0.8569, neu 0.6688, **pos 1.4743** (умеренно, мягче A, чтобы избежать агрессивного перекоса в positive).

| Конфиг | lr | Веса | Стратегия |
|--------|----|------|-----------|
| **A** (baseline) | 5e-5 | inverse | точная реализация Stage 21 |
| **B** | 2e-5 | inverse | как A, ниже lr |
| **C** | 5e-5 | sqrt_inverse | умеренный positive |

## 3. Результаты (validation, 110)

| Experiment | Best epoch | Accuracy | Macro-F1 | Negative F1 | Neutral F1 | Positive F1 |
|---|---:|---:|---:|---:|---:|---:|
| A (baseline) | 1 | 0.6636 | 0.6401 | 0.5526 | 0.7360 | 0.6316 |
| B (lr 2e-5) | 3 | 0.6909 | 0.6476 | 0.6133 | 0.7581 | 0.5714 |
| **C (sqrt weights)** | 2 | **0.7091** | **0.6619** | 0.5714 | **0.7826** | 0.6316 |

### Детали по классам и confusion matrix (rows=true neg/neu/pos)

**A** (inverse, ep1, val_loss@best 0.975, 14.5s, VRAM 0.667GB)
- pred_dist neg/neu/pos = 39/64/7 (true 37/61/12)
- per-class P/R/F1: neg 0.538/0.568/0.553, neu 0.719/0.754/0.736, pos 0.857/0.500/0.632
- cm `[[21,16,0],[14,46,1],[4,2,6]]`

**B** (inverse, lr2e-5, ep3, val_loss@best 0.944, 17.5s)
- pred_dist = 38/63/9
- per-class: neg 0.605/0.622/0.613, neu 0.746/0.771/0.758, pos 0.667/0.500/0.571
- cm `[[23,14,0],[11,47,3],[4,2,6]]`

**C** (sqrt, ep2, val_loss@best 0.797, 13.6s)
- pred_dist = 26/77/7 (true 37/61/12)
- per-class: neg 0.692/0.486/0.571, neu 0.701/0.885/0.783, pos 0.857/0.500/0.632
- cm `[[18,19,0],[6,54,1],[2,4,6]]`

### Ключевые наблюдения
- **Коллапса в один класс нет** — все 3 класса предсказываются во всех конфигурациях.
- **Positive recall = 0.50 (6/12) во всех трёх** — positive стабильно недосказывается (7–9 предсказаний vs 12 истинных), но precision высокая (0.67–0.86).
- **C** даёт лучший macro-F1 и accuracy, но **за счёт negative recall** (0.486): модель переоценивает neutral (77 vs 61). Это не «улучшение positive», а смещение к neutral.
- **B** — лучший negative F1 (0.613) и accuracy; positive F1 ниже.
- Разброс macro-F1 между конфигурациями мал (0.640–0.662, Δ≈0.022) и определяется несколькими записями (12 positive) → **статистически не значимо**.

## 4. Сравнение с Stage 21

Stage 21 использовал **другой split** (train 460 / val 81 / test 90) и другую метку (v3, до-коррекции). Его val macro-F1 0.830 (на 81) и test macro-F1 0.463 (независимый 90). Здесь val = 110 (иной состав), поэтому **0.64–0.66 напрямую НЕ сопоставимы** с 0.830. Независимый test в Stage 23.5 не использовался. Вывод «лучше/хуже Stage 21» делать нельзя.

## 5. Что можно и нельзя утверждать

**Можно:**
- Pipeline воспроизводим и обучается без коллапса; positive recall ~0.5 на validation (в отличие от test-0.083 Stage 21 — но на других данных).
- C минимально лидирует по validation macro-F1; B — по accuracy/negative.

**Нельзя:**
- Объявлять победителя: разница мала и обусловлена 12 positive-примерами.
- Сравнивать с Stage 21 (другой split).
- Делать выводы о качестве на independent test (он не использовался).

## 6. Готовность к финальной оценке на test

**Кандидат для отдельной финальной оценки на независимом test — Experiment C** (наибольший validation macro-F1), с оговоркой, что выбор предварительный. Финальная оценка на test — **отдельный шаг**, требующий согласования (в этом эксперименте test не трогался). B — запасной вариант (лучше по negative/accuracy).

## 7. Воспроизведение

```
cd /home/lina/news-sentiment
source .venv/bin/activate
python3 scripts/stage23_5_train_experiments.py
```
seed=42, детерминировано. Каждая конфигурация → `models/stage23_5/experiment_{a,b,c}/` (только лучший checkpoint; промежуточные удалены).

## 8. Артефакты

- `models/stage23_5/experiment_{a,b,c}/` — модели (model.safetensors, config.json, classes.json, history.json, result.json).
- `data/processed/stage23_5_validation_predictions.csv` — 330 строк (3×110).
- `data/reports/stage23_5_metrics.json` — полные метрики.
- `scripts/stage23_5_train_experiments.py` — генератор.
- `data/reports/stage23_5_training_experiment.md` — этот отчёт.

## 9. Ограничения

- Малый validation (12 positive) → различия не значимы.
- Вход — title (маленькая модель).
- Дисбаланс классов; positive recall ~0.5.
- 2139 не менялся; v1–v5/Split A/test/production не тронуты; commit не делался.

## 10. Технический вердикт

Эксперимент технически корректен и воспроизводим. **Лучшая по validation macro-F1 — C (0.6619)**, но превосходство над A/B минимально и не значимо. **Ни одна конфигурация не может быть объявлена победителем.** C (с B как запасным) готова к **отдельной** финальной оценке на независимом test — только после отдельного согласования.