# Stage 23.1 — Отчёт: подготовка независимого test к v4-переразметке

**Дата:** 2026-12-06
**Исходный test:** `data/processed/stage20_independent_test.csv` (не изменён).
**Инструкция:** `scripts/manual_labeling_instructions_v4.md`.

---

## 1. Фактическое количество записей

**91 запись** в исходном независимом test.

- **90 валидных** — с непустыми `title`/`text` и корректной меткой; использовались в Stage 21 (train/val/test) и в аудите Stage 22.
- **1 пустая/битая строка** (строка 91): `article_id=''`, `title=''`, `text=''`, `source=''`, `topic=''`, только `manual_label='negative'`.

**Причина расхождения 90/91:** в отчётах «90» — это валидные записи (без битой строки), «91» — сырое число строк файла. Расхождение — **одна пустая строка**, а не потеря/добавление данных. Она **сохранена** в обоих новых файлах (не удалена и не добавлена), со статусом `review_status=malformed_blank`.

## 2. Созданные файлы

| Файл | Назначение | Строк |
|------|-----------|------:|
| `data/processed/stage23_test_relabeling.csv` | **Служебная** версия: старые метки + предсказания Stage 21 (для сверки/анализа) | 91 |
| `data/processed/stage23_test_relabeling_annotator.csv` | **Для аннотатора**: без старых меток, без предсказаний, без подсказок Stage 22 | 91 |

### Столбцы

**Служебная версия** (`stage23_test_relabeling.csv`):
`article_id, title, text, source, published_at, previous_manual_label, stage21_prediction, stage21_confidence, v4_manual_label, annotator_comment, label_origin, review_status`

**Версия для аннотатора** (`stage23_test_relabeling_annotator.csv`):
`article_id, title, text, source, published_at, v4_manual_label, annotator_comment, label_origin, review_status`

- `label_origin` = `v4_recheck` у всех записей.
- `v4_manual_label` и `annotator_comment` — **пустые** (для заполнения).
- `review_status` = `pending_v4_relabel` (90) / `malformed_blank` (1).

## 3. Проверки

| Проверка | Результат |
|----------|-----------|
| Количество записей = исходный test (91) | ✅ 91 / 91 / 91 |
| `article_id` не дублируются | ✅ |
| Тексты не потеряны и не изменены | ✅ (title/text идентичны исходным) |
| Старые метки сохранены отдельно | ✅ `previous_manual_label` в служебной версии; исходный test не тронут |
| Предсказания Stage 21 только в служебной версии | ✅ 90/91 (у битой строки пусто) |
| Аннотатор не видит старые метки/предсказания | ✅ нет `previous_manual_label`/`stage21_*`; 0 подсказок Stage 22 |
| `v4_manual_label`/`annotator_comment` пусты | ✅ оба файла |
| Исходный test не изменён | ✅ sha256 до/после: `77cfacb8…fa7b30c` |

## 4. Инструкция для аннотатора

1. Откройте **только** `data/processed/stage23_test_relabeling_annotator.csv`.
2. Для каждой записи с непустым `title`/`text` проставьте `v4_manual_label` строго по `manual_labeling_instructions_v4.md`:
   - `positive` — реализованное позитивное последствие (победа, спасение, подтверждённое лечение, отмена санкций, снижение цен/рост доходов, завершение стройки, приговор/задержание виновного);
   - `negative` — реализованное негативное последствие (гибель, разрушение, теракт, приговор невиновному, рост цен/падение доходов);
   - `neutral` — заявление, прогноз, намерение, анонс, статистика, **явка/ход выборов**, предупреждение о возможном, справочная/ретроспективная информация.
3. **Не оценивайте эмоциональный тон публикации** — только последствия события.
4. Если контекста не хватает — `v4_manual_label` = `neutral` и отметьте в `annotator_comment` (или используйте `needs_context`-пометку в комментарии).
5. Пустую строку (`review_status=malformed_blank`) **не заполняйте**.
6. Свои старые метки и предсказания Stage 21 **не смотрите** — это исказит независимость.

## 5. Ограничения

Не изменены: исходный independent test, v1/v2/v3, модели Stage 14/17/21, production, backend, frontend, БД. Существующие метки не менялись. Обучение не запускалось, зависимости не устанавливались, commit не делался.

**Остановились. Ждём ручной v4-разметки `stage23_test_relabeling_annotator.csv`.**