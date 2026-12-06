# Stage 23.6 — Independent Test Evaluation (диагностическая)

**Дата:** 2026-12-06
**Режим:** диагностическая оценка. Модели НЕ обучались повторно, checkpoint/test/v1–v5/production не изменены. Commit не делался.
**Модели:** A (baseline), B (lr 2e-5), C (sqrt-inverse) — Stage 23.5.

---

## 1. Предварительный аудит test

| Проверка | Результат |
|----------|-----------|
| Исходный independent test | `data/processed/stage20_independent_test.csv` (91 строка, **90 валидных**; строка 91 пустая) |
| Метки в нём | `manual_label` — **human**, 52 neutral / 26 negative / 12 positive (**до-v4**) |
| 2-й аннотатор | `second_manual_label` пуст у всех 90 (нет human–human) |
| AI-v4 переоценка | `data/processed/stage23_test_v4_ai_labeled.csv`, `v4_manual_label` = 64 neu / 24 neg / **2 pos**, `label_origin=v4_ai_recheck`, `review_status=ai_recheck_diagnostic` — **AI, НЕ human gold** |
| Соотношение human↔AI-v4 | совпадают 52/90, расходятся 38/90 |
| Использовался ли test в Stage 23.5 | **Нет** — обучение только на `stage23_4_train/val` (441/110) |

**Вывод аудита:** канонический independent test = `stage20_independent_test.csv` (human, до-v4). AI-v4 — диагностический reference, **не** gold. **Ни один target не является чистым human-v4 gold**, поэтому оценка ниже — **диагностическая**, не окончательная human-оценка.

## 2. Проверка изоляции

| Проверка | Результат |
|----------|-----------|
| test ∩ train (article_id / текст / group) | 0 / 0 / 0 ✓ |
| test ∩ validation (article_id / текст / group) | 0 / 0 / 0 ✓ |
| Модели обучены только на Split A | ✓ (stage23_5) |
| mapping классов (все 3 модели) | negative=0, neutral=1, positive=2 ✓ |
| test не изменён | ✓ (sha256 `77cfacb8…fa7b30c`) |

## 3. Результаты (90 записей)

### 3.1 vs HUMAN target (Stage 21, до-v4) — PRIMARY

| Exp | Accuracy | Macro-F1 | Neg F1 | Neu F1 | Pos F1 | Pred (neg/neu/pos) |
|-----|--:|--:|--:|--:|--:|--|
| A | 0.5889 | 0.4001 | 0.4912 | 0.7091 | **0.0** | 31/58/1 |
| B | 0.6000 | **0.4132** | 0.5172 | 0.7222 | **0.0** | 32/56/2 |
| C | 0.5667 | 0.3352 | 0.2857 | 0.7200 | **0.0** | 16/73/1 |

- **Positive F1 = 0.0 у всех** — модели почти не предсказывают positive (1–2), и ни одно не совпадает с 12 human-positive.
- 12 human-positive — это **до-v4** записи (явка/выборы, «выписали из больницы», спорт, награды), которые v4-модели **корректно** относят к neutral/negative. Это штрафует v4-модели ( задокументированный train↔test mismatch, Stage 22).
- C **переоценивает neutral** (73 vs 52 true) → negative recall падает до 0.23.

### 3.2 vs AI-v4 target (НЕ gold) — SECONDARY

| Exp | Accuracy | Macro-F1 | Neg F1 | Neu F1 | Pos F1 (sup 2) |
|-----|--:|--:|--:|--:|--:|
| A | 0.6222 | 0.5960 | 0.4000 | 0.7213 | 0.6667 |
| B | 0.6222 | 0.5484 | 0.4286 | 0.7167 | 0.5000 |
| **C** | **0.7000** | **0.6065** | 0.3500 | 0.8029 | 0.6667 |

- C лидирует (acc 0.70, macroF1 0.6065), но **за счёт negative** (F1 0.35) и neutral-перекоса (73).
- Positive support = **2** → метрика нестабильна (1/2 или 2/2), не интерпретируется.

## 4. Сравнение

### A vs B vs C
- **vs human:** B > A > C (B лучший macroF1 0.4132; C худший 0.3352).
- **vs AI-v4:** C > A > B (C лучший 0.6065).
- **Ранжирование полностью зависит от target** — это ключевой вывод.

### Validation → Test (перенос)
| Exp | Val macroF1 | Test (human) | Test (AI-v4) |
|-----|--:|--:|--:|
| A | 0.6401 | 0.4001 | 0.5960 |
| B | 0.6476 | 0.4132 | 0.5484 |
| C | 0.6619 | **0.3352** | 0.6065 |

- **C не переносит преимущество** на human test (0.6619 → 0.3352) — падает сильнее всех.
- **B наиболее устойчив** (0.6476 → 0.4132 human; 0.5484 AI-v4).
- C «выигрывает» только на AI-v4 (neutral-heavy, 2 positive) — не gold.

### Устойчивость классов
- **positive:** крайне нестабилен (0.0 vs human; 0.5–0.67 vs AI-v4 при 2 примерах) — **не интерпретируется**.
- **negative:** C деградирует (0.29 human / 0.35 AI-v4); B стабильнее (0.52 / 0.43).
- **neutral:** стабильно высок у всех (0.71–0.80); C завышает neutral.

### Сравнение с Stage 21 (с оговорками)
- Stage 21 на том же human test: macroF1 **0.463**, acc 0.622. Здесь A/B/C = 0.33–0.41 → **не выше Stage 21** на human test. **Но** split другой (Stage 21: 460/81; Stage 23.5: 441/110) и v5 содержит 4 исправленные метки → прямое сравнение некорректно.
- На AI-v4 (Stage 21 ≈ 0.480): Stage 23.5 выше (0.55–0.61) — **AI-referenced**, не gold.

## 5. Примеры ошибок (vs human)
- **true=positive → pred neutral/negative** (до-v4 positive, v4-корректно):
  - 527/673/759 (явка на выборах) → neutral; 948 («выписали из больницы») → negative; 2729 (Медведев в финале) → neutral; 92 (наградили врачей) → neutral.
- **C, true=negative → neutral** (пере-нейтрализация): 1189 (Трамп/Куба), 1302 (Азербайджан/Иран), 14 (США/Киев).
- **C, true=neutral → negative**: 1036 (пожар ТЦ), 1580 (врач о перекусах).

## 6. Что можно / нельзя утверждать

**Можно:**
- Модели не коллапсируют; pipeline корректен; изоляция test подтверждена.
- B наиболее устойчив между target; C выигрывает только на AI-v4.

**Нельзя:**
- Объявлять победителя (ранг зависит от target; positive = 2 примера или 0.0).
- Считать AI-v4 оценку human-gold.
- Сравнивать с Stage 21 без оговорки (другой split/версия меток).
- Делать вывод о качестве positive (0.0 vs human / 2 примера vs AI-v4).

## 7. Вердикт

**Это AI-referenced / pre-v4-referenced диагностическая оценка, НЕ независимая human-v4 оценка.**
- **Победитель не объявляется.** C лидирует только на AI-v4 (не gold); на human test C **худший**, B — лучший.
- **Ни A, ни B, ни C не готовы к дальнейшему использованию как улучшение** — на human test они не превосходят Stage 21, а positive-класс не распознаётся (F1 0.0).
- **Блокирующая проблема — target test:** human-метки до-v4 (штрафуют v4-модели), AI-v4 не gold (2 positive). **Нужна человеческая v4-разметка test (gold)** для валидной оценки.

## 8. Воспроизведение

```
cd /home/lina/news-sentiment
source .venv/bin/activate
python3 scripts/stage23_6_evaluate.py
```

## 9. Артефакты

- `data/processed/stage23_6_test_predictions.csv` — 90 строк (article_id, title, true_human, true_ai_v4, pred_a/b/c).
- `data/reports/stage23_6_metrics.json` — метрики по обоим target.
- `scripts/stage23_6_evaluate.py` — оценщик.
- `data/reports/stage23_6_independent_test_evaluation.md` — этот отчёт.

## 10. Ограничения

test не изменён; модели/checkpoint/train/val/v1–v5/production/backend/frontend/БД не тронуты; обучение не запускалось; commit не делался; метки не корректировались по предсказаниям.