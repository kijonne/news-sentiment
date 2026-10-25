import logging

logger = logging.getLogger(__name__)

# Ленивая инициализация pipeline transformers
_rubert_pipeline = None

# Языки, которые поддерживает rubert-tiny2 (русский)
_SUPPORTED_LANGUAGES = {"ru", "rus", "russian"}


def _get_rubert_pipeline():
    """Возвращает кэшированный pipeline для модели rubert-tiny2."""
    global _rubert_pipeline
    if _rubert_pipeline is None:
        from transformers import pipeline
        _rubert_pipeline = pipeline(
            "text-classification",
            model="seara/rubert-tiny2-russian-sentiment",
        )
    return _rubert_pipeline


# Мапинг лейблов модели в читаемые названия
# Ключи в нижнем регистре — соответствуют result["label"].lower()
_LABEL_MAP = {
    "positive": "Положительный",
    "negative": "Негативный",
    "neutral": "Нейтральный",
    "label_0": "Негативный",
    "label_1": "Нейтральный",
    "label_2": "Положительный",
}

_LABEL_TO_SCORE = {
    "Положительный": 0.5,
    "Негативный": -0.5,
    "Нейтральный": 0.0,
}


def classify_title_rubert(title: str):
    """Классифицирует заголовок новости с помощью rubert-tiny2.

    Args:
        title: Текст заголовка.

    Returns:
        Кортеж (label, confidence) где label — "Положительный", "Негативный"
        или "Нейтральный", confidence — float от 0.0 до 1.0.
        При ошибке возвращает ("Нейтральный", None).
    """
    if not title or not title.strip():
        return "Нейтральный", None

    try:
        pipe = _get_rubert_pipeline()
        result = pipe(title[:512])[0]
        raw_label = result.get("label", "").lower()
        confidence = result.get("score")
        label = _LABEL_MAP.get(raw_label, "Нейтральный")
        return label, confidence
    except Exception as e:
        logger.error(f"rubert-tiny2 classification failed: {e}")
        return "Нейтральный", None


def analyze_sentiment(text: str) -> str:
    """Универсальный анализ тональности через rubert-tiny2.

    Возвращает читаемую метку: "Положительный", "Негативный" или "Нейтральный".
    """
    label, _ = classify_title_rubert(text)
    return label


def analyze_article_sentiment(text: str, lang: str):
    """Анализ тональности через rubert-tiny2.

    Args:
        text: Текст для анализа.
        lang: Код языка (например, "ru", "en").

    Returns:
        Кортеж (score, confidence) где:
          score — float от -1.0 до 1.0 (0.0 при нейтральной или неизвестной тональности)
          confidence — float от 0.0 до 1.0 или None при ошибке/недоступности
    """
    if not text or not text.strip():
        return 0.0, None

    if lang not in _SUPPORTED_LANGUAGES:
        logger.warning(
            f"Skipping sentiment analysis: unsupported language '{lang}'. "
            f"rubert-tiny2 supports only Russian."
        )
        return None, None

    try:
        label, confidence = classify_title_rubert(text)
        score = _LABEL_TO_SCORE.get(label, 0.0)
        return score, confidence
    except Exception as e:
        logger.error(f"Error analyzing sentiment for lang={lang}: {e}")
        return 0.0, None