import csv
import json
import os
import re
import unicodedata
from pathlib import Path

TARGET_LABELS = {"positive", "negative", "neutral"}
VALID_REVIEW_STATUSES = {"unlabeled", "predicted", "reviewed", "manual"}


def normalize_text(text: str | None) -> str:
    if not text:
        return ""
    text = unicodedata.normalize("NFC", str(text))
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def normalize_label(raw) -> str | None:
    if raw is None:
        return None
    s = str(raw).strip().lower()
    mapping = {
        "pos": "positive", "positive": "positive", "positive_news": "positive",
        "neg": "negative", "negative": "negative", "negative_news": "negative",
        "neu": "neutral", "neutral": "neutral", "none": "neutral",
    }
    return mapping.get(s)


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows, fieldnames):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fieldnames})


def write_jsonl(path, rows):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def sha256_text(text: str) -> str:
    import hashlib
    return hashlib.sha256(normalize_text(text).encode("utf-8")).hexdigest()


def group_key(title, text, source, published_at) -> str:
    # Conservative group key: normalized full text hash + source. Date not used to avoid cross-source leakage by hash only.
    base = normalize_text(text) or normalize_text(title)
    return sha256_text(base + "|" + (source or ""))
