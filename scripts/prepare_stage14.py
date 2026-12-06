"""Stage 14 — подготовка стратифицированного разбиения 70/15/15.

Источник: data/processed/stage12_manual_labeling.csv (300 строк).
Вход для обучения: title (заголовок) — как в Stage 11 (классификация заголовков).
Целевая переменная: manual_label.

Разбиение: 70% train / 15% validation / 15% test, стратифицированное по классу,
с фиксированным seed. Одинаковые тексты (title) не попадают в разные выборки.
"""

import csv
import json
import random
import re
from collections import Counter, defaultdict
from pathlib import Path
from sklearn.model_selection import train_test_split

SEED = 42
ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data/processed/stage12_manual_labeling.csv"
OUT = ROOT / "data/processed"
VALID = {"positive", "negative", "neutral"}


def norm(t):
    t = (t or "").lower().strip()
    t = re.sub(r"\d{1,2}:\d{2}\s*$", "", t)
    t = re.sub(r"[^\w\s]", " ", t, flags=re.UNICODE)
    return re.sub(r"\s+", " ", t).strip()


def main():
    random.seed(SEED)
    with open(SRC, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    data = []
    for r in rows:
        title = (r.get("title") or "").strip()
        label = (r.get("manual_label") or "").strip().lower()
        if title and label in VALID:
            data.append({"article_id": r["article_id"], "title": title, "label": label})

    print(f"Загружено: {len(data)} | распределение: {dict(Counter(d['label'] for d in data))}")
    assert len(data) == 300, f"Ожидалось 300, получено {len(data)}"

    # Группы по нормализованному заголовку (защита от утечки одинаковых текстов)
    groups = defaultdict(list)
    for d in data:
        groups[norm(d["title"])].append(d)
    multi = {k: v for k, v in groups.items() if len(v) > 1}
    print(f"Групп с одинаковым заголовком (>1): {len(multi)}")

    # Стратифицированное разбиение 70/15/15.
    # train_test_split не поддерживает groups напрямую; т.к. в наших данных
    # все группы по 1, используем стратификацию по строкам + проверку отсутствия
    # пересечения заголовков между выборками.
    train, temp = train_test_split(
        data, test_size=0.30, stratify=[d["label"] for d in data], random_state=SEED
    )
    val, test = train_test_split(
        temp, test_size=0.50, stratify=[d["label"] for d in temp], random_state=SEED
    )

    # Проверка отсутствия утечки заголовков
    tr_t = {norm(d["title"]) for d in train}
    va_t = {norm(d["title"]) for d in val}
    te_t = {norm(d["title"]) for d in test}
    assert not (tr_t & va_t), "Утечка train/val по заголовку!"
    assert not (tr_t & te_t), "Утечка train/test по заголовку!"
    assert not (va_t & te_t), "Утечка val/test по заголовку!"

    for split, name in ((train, "stage14_train.csv"), (val, "stage14_validation.csv"), (test, "stage14_test.csv")):
        with open(OUT / name, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["article_id", "title", "label"])
            w.writeheader()
            w.writerows(split)

    meta = {
        "seed": SEED,
        "source": str(SRC.relative_to(ROOT)),
        "input_field": "title",
        "label_field": "manual_label",
        "n_total": len(data),
        "n_train": len(train),
        "n_val": len(val),
        "n_test": len(test),
        "dist_total": dict(Counter(d["label"] for d in data)),
        "dist_train": dict(Counter(d["label"] for d in train)),
        "dist_val": dict(Counter(d["label"] for d in val)),
        "dist_test": dict(Counter(d["label"] for d in test)),
        "title_leakage": 0,
        "multi_title_groups": len(multi),
    }
    (OUT / "stage14_split_meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(meta, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()