# Stage 21 — Интеграция production-модели тональности в MoodNews

**Дата:** 2026-12-06
**Режим:** интеграция без обучения. Датасеты v1–v5, Split A, independent test, checkpoint Stage 21, backend/frontend/БД-данные не изменялись массово. Commit не делался.

---

## 1. Как была устроена интеграция ДО изменений

- Точка входа анализа: `backend/app/services/sentiment.py` (ленивая загрузка HF `pipeline`).
- Выбор модели: настройки `SENTIMENT_CLASSIFIER` (`existing`/`finetuned`) и `SENTIMENT_MODEL_DIR`.
- **Фактически использовалась базовая модель** `seara/rubert-tiny2-russian-sentiment` (`SENTIMENT_CLASSIFIER=existing` по умолчанию), а не Stage 21:
  - `backend/.env` не задавал `SENTIMENT_CLASSIFIER` → значение по умолчанию `existing`;
  - корневой `.env` задавал `finetuned`, но при запуске из `backend/` (CWD=backend) грузится `backend/.env`;
  - в Docker переменные `SENTIMENT_*` не задавались → снова `existing`.
- **Путь к модели был относительным** (`models/rubert-news-sentiment`) и при CWD=backend указывал в несуществующий `backend/models`; в Docker каталог `models/` вообще не был смонтирован.
- `SENTIMENT_DEVICE` (auto/cpu/cuda) **не использовался** — pipeline грузился без явного устройства.
- Inference выполнялся **дважды на новость** и по **разным входам**: `analyze_article_sentiment(title+summary+content)` для score/confidence и `classify_title_rubert(title)` для метки → score и label могли не соответствовать друг другу.
- Сохранение: `scraper._save_article` → таблица `sentiment_analysis` (`model_name`, `model_version`, `sentiment_score`, `sentiment_label`, `confidence`, `is_current`) + дублирующие поля в `articles`/`user_articles`. `is_current` у предыдущих записей **не снимался** (select-заглушка), а новая запись не флашилась до следующего update.
- API: `GET /api/sentiment-analysis`, `/api/sentiment-analysis/article/{id}/latest`, `/user-article/{id}/latest`, `/models`; аналитика — `GET /api/analytics/*`.
- Frontend уже корректно обрабатывает 3 класса: `utils/format.js` `getArticleSentiment` читает `sentiment_label` (positive/negative/neutral), `getSentimentLabel` → Позитивный/Негативный/Нейтральный; `NewsDetailPage`, `StatsGrid`, `AnalyticsPage` используют эти поля.

## 2. Какой checkpoint Stage 21 фактически используется

- **`models/rubert-news-sentiment-stage21/`** (config.json `id2label {0:negative,1:neutral,2:positive}`, `label2id` обратный; `architectures BertForSequenceClassification`; base `cointegrated/rubert-tiny2`).
- В контейнере: `/app/models/rubert-news-sentiment-stage21` (volume `./models:/app/models`).
- Подтверждение из логов контейнера:
  `Sentiment model loaded: /app/models/rubert-news-sentiment-stage21 (device=cpu, classes=['Негативный', 'Нейтральный', 'Положительный'])`.
- Эксперименты Stage 23.5 (A/B/C) **не подключались**.

## 3. Какие файлы изменены и зачем

| Файл | Изменение | Зачем |
|------|-----------|-------|
| `backend/app/services/sentiment.py` | Переписан: ручная загрузка tokenizer+model (один раз, потокобезопасно), `max_length=256`, softmax+argmax, `SENTIMENT_DEVICE` (auto/cpu/cuda + fallback CPU), разрешение пути относительно CWD/корня репо, fallback на базовую модель, обработка пустых/длинных/ошибочных вводов, `analyze_title()` (единый score+label+confidence) | Корректная работа Stage 21, CUDA/CPU, single-load, input=title |
| `backend/app/services/scraper.py` | Один inference по `title` через `asyncio.to_thread(analyze_title, ...)`; согласованные label/score; `is_current` реально снимается (update) + flush после add | Убрат двойной inference и рассинхрон label/score; не блокировать event loop; корректный `is_current` без дублей |
| `backend/app/config.py` | Defaults → `SENTIMENT_CLASSIFIER=finetuned`, `SENTIMENT_MODEL_DIR=models/rubert-news-sentiment-stage21` | Stage 21 по умолчанию |
| `backend/.env` | Добавлены `SENTIMENT_CLASSIFIER=finetuned`, `SENTIMENT_MODEL_DIR=...stage21`, `SENTIMENT_DEVICE=auto` | Локальный запуск из `backend/` |
| `.env` (корневой) | `SENTIMENT_MODEL_DIR` → `...stage21`, добавлен `SENTIMENT_DEVICE=auto` | Запуск из корня репо |
| `docker-compose.yml` | Volume `./models:/app/models` + env `SENTIMENT_CLASSIFIER/MODEL_DIR/DEVICE` | Доступность Stage 21 в контейнере |
| `backend/tests/test_sentiment_service.py` | Новые тесты (12) | Покрытие mapping/confidence/пустой/длинный/ошибка/API-сохранение/реальный smoke |

Не изменены: `newsapi.py` (не подключён к приложению), frontend (уже корректен), модели/датасеты/test.

## 4. Как теперь проходит inference (от новости до результата)

1. Новость поступает в `ScraperService.scrape_source` / `scrape_with_parsers`.
2. Проверка дубля по `Article.url` (существующие URL пропускаются).
3. `await asyncio.to_thread(analyze_title, title, lang)` — в отдельном потоке:
   - пустой заголовок → `(0.0, "Нейтральный", None)`;
   - неподдерживаемый язык → `(None, None, None)` (поля тональности не пишутся);
   - иначе: токенизация `max_length=256`, `model.eval()`, logits → softmax → argmax → `(score ∈ {-0.5,0,0.5}, label_ru, confidence=prob)`.
4. `_resolve_sentiment_label(label_ru)` → enum `SentimentLabel`.
5. `_save_article` создаёт `Article` с `sentiment_score/label/confidence` и (если не None) запись `SentimentAnalysis` (`is_current=True`, предыдущие → `False`).
6. `GET /api/analytics/articles` / `/api/sentiment-analysis/...` отдают данные; frontend показывает метку.

## 5. Задействованные API endpoints

- `GET /api/sentiment-analysis` (список, фильтры `article_id`, `model_name`, `is_current`).
- `GET /api/sentiment-analysis/article/{article_id}/latest`.
- `GET /api/sentiment-analysis/user-article/{user_article_id}/latest`.
- `GET /api/sentiment-analysis/models`.
- `GET /api/analytics/stats`, `/trend`, `/sentiment-trend`, `/by-source`, `/articles` (фильтр/сортировка по `sentiment_label`), `/summary`, `/top-topics`, `/heatmap`, `/sources-comparison`.

## 6. Загрузка модели и CUDA/CPU

- Модель и токенизатор грузятся **один раз** (кэш `_MODEL`, `threading.Lock`), не при каждом запросе.
- Устройство: `SENTIMENT_DEVICE=auto` → CUDA при доступности, иначе CPU; `cuda` без GPU → warning + CPU; `cpu` → явно CPU.
- В Docker (CPU) — `device=cpu`; на хосте с GPU (root `.venv`) — `device=cuda` (проверено).
- Inference вынесен в `asyncio.to_thread` — не блокирует event loop.
- Ошибки загрузки/inference логируются и деградируют до `("Нейтральный", None)` / пропуска полей, не ломая обработку других новостей.

## 7. Тестирование (команды и результаты)

Реальная модель Stage 21 (CUDA, root `.venv`):
- загрузка + `id2label {0:negative,1:neutral,2:positive}` ✓; положительный пример → `Положительный 0.5907`; длинный заголовок → 122 токена (<256); пустой → `Нейтральный/None`.

Контейнер (Stage 21, CPU), `python -m pytest tests/test_sentiment_service.py -v`:
- **12 passed** (mapping 3 классов, confidence=softmax, пустой заголовок, усечение до 256, обработка ошибки, `label_to_score`, неподдерживаемый язык, согласованность label/score, реальный smoke Stage 21, сохранение `is_current`).

Полный backend-набор `python -m pytest tests/`:
- **20 passed, 2 failed**. Оба падения — `tests/test_market.py` (`AsyncClient(app=app, ...)` несовместим с установленным httpx) — **предсуществующая проблема, не связана с интеграцией**.

API на работающем сервере:
- `GET /health` → `{"status":"healthy",...}` ✓
- `GET /api/sentiment-analysis` → записи с `sentiment_label`, `sentiment_score`, `confidence` ✓
- `GET /api/analytics/stats?days=30` → `total 1458, positive 45, negative 112, neutral 1301` ✓

Полный путь inference→БД (тестовая БД, cleanup):
- `article.sentiment = POSITIVE / 0.5 / 0.5907`; `sentiment_analysis = ('finetuned','positive',0.5,0.5907,is_current=True)` ✓

Frontend:
- `npm run lint` в контейнере не запускается: **нет ESLint-конфига** (`eslint couldn't find a configuration file`) — предсуществующая проблема окружения. Frontend не менялся; 3 класса обрабатываются корректно по коду.

## 8. Оставшиеся проблемы

1. **`test_market.py` падает** (старый `AsyncClient(app=...)`) — предсуществующий баг теста, не часть интеграции.
2. **Frontend lint не настроен** (нет `.eslintrc`/`eslint.config`) — предсуществующая проблема.
3. **`model_name` в БД = `"finetuned"`** (режим классификатора), `model_version="1.0"` — не идентифицирует конкретный checkpoint. Рекомендация: в будущем писать `rubert-news-sentiment-stage21`.
4. **Существующие ~1458 статей** в dev-БД сохраняют старую тональность (базовая модель) — интеграция применяется к **новым** статьям; массовый пересчёт не делался (запрещено).
5. Внешние RSS-фиды частично недоступны (301/404) — предсуществующее, не влияет на модель.
6. Docker-образ не содержит `pytest` (устанавливается вручную для прогона тестов).

## 9. Итоговый статус

**Stage 21 подключена как текущая production-модель и готова к использованию.**
- Контейнер `news-sentiment-backend` healthy, грузит `/app/models/rubert-news-sentiment-stage21` (CPU), новые статьи анализируются Stage 21 и сохраняются в `sentiment_analysis`/`articles`.
- Mapping классов корректен (negative=0/neutral=1/positive=2), confidence = вероятность предсказанного класса, пустые/длинные заголовки и ошибки обрабатываются безопасно.
- Все профильные тесты (12/12) проходят; 2 падения `test_market` — предсуществующие и не связаны с интеграцией.
- Ограничения (исторические данные, `model_name`, lint, market-тест) задокументированы и не блокируют использование.