# Stage 17 — Phase 6–7: Обучение и тестирование модели v2

**Дата:** 2026-12-06
**Модель:** `cointegrated/rubert-tiny2` (базовая, локальный кэш HF).
**Результат:** `models/rubert-news-sentiment-stage17/` (изолированно от Stage 14 и production).
**Датасет:** `moodnews_manual_dataset_v1.csv` (500) → split train 316 / val 79 / test 60; Stage 14 test (45) held-out.

---

## 1. Данные и разбиение

| Набор | Всего | positive | negative | neutral | Источник |
|-------|------:|---------:|---------:|--------:|----------|
| train | 316 | 67 | 113 | 136 | Stage12 206 + Stage15 110 |
| validation | 79 | 17 | 28 | 34 | Stage12 49 + Stage15 30 |
| test (Stage17) | 60 | 8 | 31 | 21 | Stage15 60 |
| **Stage14 test (held-out)** | **45** | 11 | 13 | 21 | Stage12 (не трогается) |

- Утечки текстов/событий между train/val/test: **0** (проверено программно).
- Stage 14 test (45) **не использовался** для обучения/тюнинга.
- Seed 42, class weights включены.

## 2. Параметры обучения

| Параметр | Значение |
|----------|----------|
| base | cointegrated/rubert-tiny2 |
| lr | 5e-5 |
| epochs запрошено / факт | 8 / **3** (early stopping, patience 2) |
| batch | 8 |
| max_length | 256 |
| class weights | да (`n/(3·count)`) |
| seed | 42 |
| device | CUDA (RTX 5060) |
| лучшая эпоха | 1 (val macro F1 0.649) |

История val macro F1: эпоха 1 → **0.649**, 2 → 0.601, 3 → 0.604 (остановка).

## 3. Оценка

### 3.1. На Stage17 test (60, независимый, adjudicated-метки)

- **accuracy:** 0.700
- **macro F1:** 0.615

| Класс | Precision | Recall | F1 | Support |
|-------|-----------|--------|----|---------|
| negative | 0.727 | 0.774 | 0.750 | 31 |
| neutral | 0.640 | 0.762 | 0.696 | 21 |
| positive | 1.000 | 0.250 | 0.400 | 8 |

Confusion matrix `[neg, neu, pos]`:
```
true neg [24  7  0]
true neu [ 5 16  0]
true pos [ 4  2  2]
```
Pred dist: neg 33 / neu 25 / pos 2. Предсказанные классы: **все три**.

### 3.2. На Stage14 test (45, фиксированный бенчмарк, оригинальные метки)

- **accuracy:** 0.511
- **macro F1:** 0.458

| Класс | Precision | Recall | F1 | Support |
|-------|-----------|--------|----|---------|
| negative | 0.400 | 0.615 | 0.485 | 13 |
| neutral | 0.591 | 0.619 | 0.605 | 21 |
| positive | 0.667 | 0.182 | 0.286 | 11 |

Confusion matrix:
```
true neg [8 5 0]
true neu [7 13 1]
true pos [5 4 2]
```
Pred dist: neg 20 / neu 22 / pos 3.

## 4. Проверки качества

- **Коллапс в один класс:** нет — модель предсказывает все три класса на обоих тестах.
- **Распознаёт ли positive:** слабо. Recall 0.25 (Stage17 test) и 0.18 (Stage14 test); precision высокая (1.0 / 0.67), т.е. positive почти не предсказывается, но когда предсказывается — обычно верно.
- **Negative:** recall хороший (0.77 / 0.62), но много ложных neutral.
- **Neutral:** не чрезмерно; на Stage14 test neutral 22/45 (близко к истине 21).
- **Что классифицируется неверно:** positive → negative/neutral (главная потеря); neutral ↔ negative (взаимная путаница). На Stage14 test 5 positive ушли в negative, 4 — в neutral.

## 5. Ключевое наблюдение

На **Stage14 test** (фиксированный бенчмарк) Stage 17 **хуже** Stage 14 (macro F1 0.458 против 0.533). На **Stage17 test** (домашнее распределение, adjudicated-метки) Stage 17 **лучше** Stage 14 (0.615 против 0.557). Причина — разное распределение меток: adjudication сместил 23/39 спорных в `neutral`, что уменьшило positive-сигнал и согласие с оригинальными метками Stage14 test. Подробное сравнение — в `stage17_comparison_report.md`.

## 6. Вывод

- Обучение реально выполнено на GPU (3 эпохи, early stopping), модель не коллапсировала, распознаёт все три класса.
- Слабейший класс — **positive** (низкий recall) у обеих моделей.
- **Нет оснований считать Stage 17 лучше** по главной метрике (macro F1) на фиксированном Stage14 test — там она хуже. Улучшение на Stage17 test объясняется совпадением распределения, а не лучшей генерализацией.

**Ограничения соблюдены:** Stage 14 test не использовался для обучения/тюнинга; Stage 14 и production не перезаписаны; backend/frontend/БД не тронуты; зависимости не устанавливались; commit не делался.