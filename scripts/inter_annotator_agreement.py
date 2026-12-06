#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Скрипт анализа межаннотаторской согласованности (Krippendorff's alpha)
для пилота ручной разметки MoodNews.

Требования:
- сопоставлять разметки по article_id;
- проверять допустимые классы (positive, negative, neutral);
- считать процент полного совпадения;
- строить confusion matrix;
- считать Krippendorff's alpha для номинальных меток;
- выводить количество совпадающих и несовпадающих записей;
- отдельно показывать записи, требующие разбирательства;
- не запускать расчёт до получения заполненной второй разметки;
- если библиотека для расчёта alpha отсутствует, сообщить об этом и
  предложить безопасный вариант установки.
"""

import csv
import sys
import os
from collections import Counter, defaultdict

VALID_CLASSES = {"positive", "negative", "neutral"}


def load_csv(path):
    """Загрузить CSV в список словарей."""
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_annotations(piilot_path, second_path):
    """
    Загрузить разметку обоих аннотаторов и сопоставить по article_id.
    Возвращает список кортежей (article_id, label1, label2)
    только для записей, где обе метки присутствуют.
    """
    pilot = load_csv(piilot_path)
    second = load_csv(second_path)

    # Индекс второй разметки по article_id
    second_by_id = {}
    for r in second:
        aid = (r.get("article_id") or "").strip()
        if aid:
            second_by_id[aid] = r

    matched = []
    second_only = []
    pilot_only = []

    for r in pilot:
        aid = (r.get("article_id") or "").strip()
        if aid in second_by_id:
            l1 = (r.get("manual_label") or "").strip().lower()
            l2 = (second_by_id[aid].get("second_manual_label") or "").strip().lower()
            matched.append((aid, l1, l2, r.get("title", "")))
        else:
            pilot_only.append(r)

    # Записи, которые есть только во второй разметке
    pilot_ids = {(r.get("article_id") or "").strip() for r in pilot}
    for r in second:
        aid = (r.get("article_id") or "").strip()
        if aid not in pilot_ids:
            second_only.append(r)

    return matched, pilot_only, second_only


def validate_label(label):
    """Проверить, что метка является допустимой."""
    return label in VALID_CLASSES


def compute_agreement(matched):
    """
    Вычислить процент полного совпадения и построить confusion matrix.
    matched: список кортежей (article_id, label1, label2, title)
    """
    total = len(matched)
    exact_match = 0
    mismatch = []

    # Confusion matrix: rows = annotator 1, cols = annotator 2
    confusion = defaultdict(lambda: Counter())

    for aid, l1, l2, title in matched:
        l1_valid = validate_label(l1)
        l2_valid = validate_label(l2)

        if l1_valid and l2_valid:
            confusion[l1][l2] += 1
            if l1 == l2:
                exact_match += 1
            else:
                mismatch.append((aid, l1, l2, title))
        elif l1_valid and not l2_valid:
            # А second annotation invalid
            mismatch.append((aid, l1, f"<invalid:{l2}>", title))
        elif not l1_valid and l2_valid:
            mismatch.append((aid, f"<invalid:{l1}>", l2, title))
        else:
            mismatch.append((aid, f"<invalid:{l1}>", f"<invalid:{l2}>", title))

    agreement_percent = (exact_match / total * 100) if total > 0 else 0.0

    return {
        "total": total,
        "exact_match": exact_match,
        "mismatch": mismatch,
        "confusion": confusion,
        "agreement_percent": agreement_percent,
    }


def compute_krippendorff_alpha(matched):
    """
    Вычислить Krippendorff's alpha для номинальных меток.
    matched: список кортежей (article_id, label1, label2, title)
    """
    # Подготовить данные в формате, подходящем для krippendorff:
    # единицы анализа = статьи, кодировщики = 2 аннотатора
    # Значения = метки или None для отсутствующих

    # Собрать все уникальные метки
    all_labels = set()
    for aid, l1, l2, title in matched:
        if validate_label(l1):
            all_labels.add(l1)
        if validate_label(l2):
            all_labels.add(l2)

    if not all_labels:
        return None, 0, 0

    # Создать матрицу данных: для каждой статьи список значений кодировщиков
    # None означает отсутствие данных
    data = []  # список списков: [coder1_value, coder2_value] или [value, None]
    units = []
    for aid, l1, l2, title in matched:
        v1 = l1 if validate_label(l1) else None
        v2 = l2 if validate_label(l2) else None
        data.append([v1, v2])
        units.append(aid)

    if not data:
        return None, 0, 0

    n_units = len(data)
    n_coders = 2
    n_values = len(all_labels)
    value_to_index = {val: i for i, val in enumerate(sorted(all_labels))}

    # Матрица agree: agree[value][unit] = количество кодировщиков, присвоивших value единице unit
    agree = [[0] * n_units for _ in range(n_values)]

    for u, (v1, v2) in enumerate(data):
        if v1 is not None:
            agree[value_to_index[v1]][u] += 1
        if v2 is not None:
            agree[value_to_index[v2]][u] += 1

    # Для каждой единицы анализа количество кодировщиков, které её оценили
    n_coders_per_unit = [sum(1 for v in [v1, v2] if v is not None) for v1, v2 in data]

    m = n_coders  # количество кодировщиков (фиксированно 2)
    n = n_units  # количество единиц анализа
    k = n_values  # количество категорий

    # Сумма по всем единицам и категориям о(n_u * (n_u - 1))
    sum_n_u_choose_2 = sum(
        n_c * (n_c - 1) for n_c in n_coders_per_unit
    )

    # Сумма по всем категориям о(n_kj * (n_kj - 1))
    sum_d_kj_choose_2 = 0
    for val_idx in range(k):
        n_kj = sum(agree[val_idx])
        sum_d_kj_choose_2 += n_kj * (n_kj - 1)

    # Сумма по всем единицам и категориям о(n_ukj * (n_ukj - 1))
    sum_d_ukj_choose_2 = 0
    for u in range(n):
        for val_idx in range(k):
            n_ukj = agree[val_idx][u]
            sum_d_ukj_choose_2 += n_ukj * (n_ukj - 1)

    # Диссисиденс D_o (observed disagreement)
    do = sum_d_ukj_choose_2 / sum_n_u_choose_2 if sum_n_u_choose_2 > 0 else 0.0

    # Диссисиденс D_e (expected disagreement)
    # p_k = доля всех присваиваний, приходящихся на категорию k
    total_assignments = sum(n_coders_per_unit)
    p_k_list = []
    for val_idx in range(k):
        n_kj = sum(agree[val_idx])
        p_kj = n_kj / total_assignments if total_assignments > 0 else 0.0
        p_k_list.append(p_kj)

    de = sum(p_k * p_k for p_k in p_k_list)

    # Krippendorff's alpha
    alpha = 1.0 - (do / de) if de > 0 else 1.0

    return alpha, total, exact_match


def print_confusion_matrix(confusion, labels):
    """Напечатать confusion matrix в виде таблицы."""
    print("\nConfusion matrix (rows = annotator 1, cols = annotator 2):")
    print(f"{'':<15}", end="")
    for label in labels:
        print(f"{label:<15}", end="")
    print()
    for row_label in labels:
        print(f"{row_label:<15}", end="")
        for col_label in labels:
            print(f"{confusion[row_label][col_label]:<15}", end="")
        print()


def main():
    pilot_path = "data/processed/pilot_manual_labeling.csv"
    second_path = "data/processed/second_annotator_pilot.csv"

    # Проверка существования файлов
    if not os.path.exists(pilot_path):
        print(f"ОШИБКА: Файл не найден: {pilot_path}")
        sys.exit(1)
    if not os.path.exists(second_path):
        print(f"ОШИБКА: Файл не найден: {second_path}")
        print("Второй аннотатор ещё не заполнил файл. Запустите скрипт повторно после заполнения.")
        sys.exit(1)

    matched, pilot_only, second_only = load_annotations(pilot_path, second_path)

    print(f"Записей в пилоте (первый аннотатор): {len(pilot_only) + len(matched)}")
    print(f"Записей во втором пилоте: {len(second_only) + len(matched)}")
    print(f"Сопоставлено по article_id: {len(matched)}")
    print(f"Только в первом пилоте: {len(pilot_only)}")
    print(f"Только во втором пилоте: {len(second_only)}")

    if len(matched) == 0:
        print("\nНет общих записей для сравнения. Second annotator ещё не заполнил файл.")
        sys.exit(0)

    # Проверка валидности меток
    invalid_labels = []
    for aid, l1, l2, title in matched:
        if not validate_label(l1):
            invalid_labels.append((aid, "pilot", l1, title))
        if not validate_label(l2):
            invalid_labels.append((aid, "second", l2, title))

    if invalid_labels:
        print(f"\nОШИБКА: Найдены недопустимые метки:")
        for aid, source, label, title in invalid_labels:
            print(f"  article_id={aid}, source={source}, label={label!r}, title={title[:80]}")
        sys.exit(1)

    # Расчёт согласованности
    result = compute_agreement(matched)
    alpha, total_n, exact_n = compute_krippendorff_alpha(matched)

    print(f"\n=== Результаты межаннотаторской проверки ===")
    print(f"Всего сопоставленных записей: {result['total']}")
    print(f"Полных совпадений: {result['exact_match']}")
    print(f"Несовпадений: {result['total'] - result['exact_match']}")
    print(f"Процент полного совпадения: {result['agreement_percent']:.2f}%")

    print_confusion_matrix(result['confusion'], sorted(VALID_CLASSES))

    print(f"\nKrippendorff's alpha: {alpha:.4f}" if alpha is not None else "Krippendorff's alpha: не вычислим (недостаточно данных)")

    print(f"\nЗаписи, требующие разбирательства (несовпадение меток):")
    for aid, l1, l2, title in result['mismatch']:
        print(f"  article_id={aid}: pilot={l1!r}, second={l2!r} | {title[:80]}")


if __name__ == "__main__":
    main()
