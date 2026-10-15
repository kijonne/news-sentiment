import logging

logger = logging.getLogger(__name__)

# Ленивая инициализация pipeline transformers
_rubert_pipeline = None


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
_LABEL_MAP = {
    "positive": "Положительный",
    "negative": "Негативный",
    "neutral": "Нейтральный",
    "LABEL_0": "Негативный",
    "LABEL_1": "Нейтральный",
    "LABEL_2": "Положительный",
}

_LABEL_TO_SCORE = {
    "Положительный": 0.5,
    "Негативный": -0.5,
    "Нейтральный": 0.0,
}


def classify_title_rubert(title: str) -> str:
    """Классифицирует заголовок новости с помощью rubert-tiny2.

    Args:
        title: Текст заголовка.

    Returns:
        Строка: "Положительный", "Негативный" или "Нейтральный".
    """
    if not title or not title.strip():
        return "Нейтральный"

    try:
        pipe = _get_rubert_pipeline()
        result = pipe(title[:512])[0]
        raw_label = result.get("label", "").lower()
        return _LABEL_MAP.get(raw_label, "Нейтральный")
    except Exception as e:
        logger.error(f"rubert-tiny2 classification failed: {e}")
        return "Нейтральный"


def analyze_sentiment(text: str) -> str:
    """Универсальный анализ тональности через rubert-tiny2.

    Возвращает читаемую метку: "Положительный", "Негативный" или "Нейтральный".
    """
    return classify_title_rubert(text)


def analyze_article_sentiment(text: str, lang: str) -> float:
    """Анализ тональности через rubert-tiny2.

    Args:
        text: Текст для анализа.
        lang: Код языка.

    Returns:
        Float score от -1.0 до 1.0.
    """
    if not text or not text.strip():
        return 0.0
    try:
        label = classify_title_rubert(text)
        return _LABEL_TO_SCORE.get(label, 0.0)
    except Exception as e:
        logger.error(f"Error analyzing sentiment for lang={lang}: {e}")
        return 0.0