"""Анализ тональности заголовка новости через дообученную модель Stage 21.

Модель: ``models/rubert-news-sentiment-stage21`` (cointegrated/rubert-tiny2,
3 класса: negative=0, neutral=1, positive=2). Вход — заголовок (``title``),
``max_length=256`` (как при обучении). Модель и токенизатор загружаются один
раз и кэшируются; запросы, не требующие БД/GPU, безопасно выполняются в
отдельном потоке (см. ``asyncio.to_thread`` на стороне вызывающего кода).

Поддерживается выбор устройства (CUDA/CPU) через настройки ``SENTIMENT_DEVICE``
(``auto``/``cpu``/``cuda``) с fallback на CPU, а также выбор модели через
``SENTIMENT_CLASSIFIER`` (``finetuned`` — Stage 21, ``existing`` — базовая
``seara/rubert-tiny2-russian-sentiment``).
"""

import logging
import threading
from pathlib import Path

logger = logging.getLogger(__name__)

# Языки, которые поддерживает rubert-tiny2 (русский)
_SUPPORTED_LANGUAGES = {"ru", "rus", "russian"}

# Кэш загруженной модели: (tokenizer, model, device, idx2label_ru)
_MODEL = None
_MODEL_FAILED = False
_MODEL_LOCK = threading.Lock()

# Маппинг лейблов модели в читаемые названия.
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

# Порядок классов по умолчанию (Stage 21: negative=0, neutral=1, positive=2)
_DEFAULT_IDX2LABEL_RU = ["Негативный", "Нейтральный", "Положительный"]


def _classifier_name():
    try:
        from app.config import get_settings
        return (get_settings().SENTIMENT_CLASSIFIER or "finetuned").lower()
    except Exception:
        return "finetuned"


def _model_dir():
    try:
        from app.config import get_settings
        return get_settings().SENTIMENT_MODEL_DIR
    except Exception:
        return "models/rubert-news-sentiment-stage21"


def _max_length():
    try:
        from app.config import get_settings
        return get_settings().SENTIMENT_MAX_LENGTH
    except Exception:
        return 256


def _resolve_device():
    """Возвращает torch-устройство с fallback на CPU."""
    try:
        from app.config import get_settings
        requested = (get_settings().SENTIMENT_DEVICE or "auto").lower()
    except Exception:
        requested = "auto"

    import torch

    if requested == "cpu":
        return "cpu"
    if requested == "cuda":
        if torch.cuda.is_available():
            return "cuda"
        logger.warning("SENTIMENT_DEVICE=cuda, но CUDA недоступна — использую CPU")
        return "cpu"
    # auto
    return "cuda" if torch.cuda.is_available() else "cpu"


def _resolve_model_dir() -> Path:
    """Разрешает путь к модели относительно CWD или корня репозитория.

    Относительный путь ``models/...`` при запуске из ``backend/`` (CWD=backend)
    не существует, поэтому используется корень репозитория (родитель ``backend``).
    В Docker CWD=/app и модели смонтированы в /app/models — путь существует.
    """
    raw = _model_dir()
    p = Path(raw)
    if p.is_absolute():
        return p
    try:
        if p.exists():
            return p
    except OSError:
        pass
    # backend/app/services/sentiment.py -> parents[3] == корень репозитория
    repo_root = Path(__file__).resolve().parents[3]
    return repo_root / p


def _build_idx2label_ru(model):
    """Строит список русских меток по индексу класса из config модели."""
    id2label = getattr(model.config, "id2label", None) or {}
    num_labels = getattr(model.config, "num_labels", len(id2label)) or 3
    result = []
    for i in range(num_labels):
        raw = str(id2label.get(i, id2label.get(str(i), f"label_{i}"))).lower()
        result.append(_LABEL_MAP.get(raw, _DEFAULT_IDX2LABEL_RU[i] if i < 3 else "Нейтральный"))
    return result


def _load_model():
    """Ленивая загрузка модели (один раз, потокобезопасно).

    Возвращает кортеж ``(tokenizer, model, device, idx2label_ru)`` или ``None``
    при ошибке. При недоступности finetuned-модели происходит fallback на
    базовую модель ``seara/rubert-tiny2-russian-sentiment``.
    """
    global _MODEL, _MODEL_FAILED
    if _MODEL is not None:
        return _MODEL
    if _MODEL_FAILED:
        return None

    with _MODEL_LOCK:
        if _MODEL is not None:
            return _MODEL
        if _MODEL_FAILED:
            return None
        try:
            import torch  # noqa: F401
            from transformers import AutoModelForSequenceClassification, AutoTokenizer

            classifier = _classifier_name()
            if classifier == "finetuned":
                model_name = str(_resolve_model_dir())
            else:
                model_name = "seara/rubert-tiny2-russian-sentiment"

            device = _resolve_device()
            tokenizer = AutoTokenizer.from_pretrained(model_name)
            model = AutoModelForSequenceClassification.from_pretrained(model_name)
            model.to(device)
            model.eval()
            idx2label_ru = _build_idx2label_ru(model)
            _MODEL = (tokenizer, model, device, idx2label_ru)
            logger.info(
                "Sentiment model loaded: %s (device=%s, classes=%s)",
                model_name, device, idx2label_ru,
            )
            return _MODEL
        except Exception as e:
            logger.error("Failed to load sentiment model: %s", e)
            _MODEL_FAILED = True
            return None


def _classify_text(text: str):
    """Классифицирует текст. Возвращает (label_ru, confidence) или None."""
    loaded = _load_model()
    if loaded is None:
        return None
    tokenizer, model, device, idx2label_ru = loaded

    import torch

    try:
        encoded = tokenizer(
            text, truncation=True, max_length=_max_length(), return_tensors="pt"
        )
        encoded = {k: v.to(device) for k, v in encoded.items()}
        with torch.no_grad():
            logits = model(**encoded).logits
        probs = torch.softmax(logits, dim=-1)[0]
        idx = int(torch.argmax(probs))
        label = idx2label_ru[idx] if idx < len(idx2label_ru) else "Нейтральный"
        return label, float(probs[idx])
    except Exception as e:
        logger.error("Sentiment inference failed: %s", e)
        return None


def label_to_score(label: str) -> float:
    """Переводит читаемую метку в числовой балл (-0.5 / 0.0 / 0.5)."""
    return _LABEL_TO_SCORE.get(label, 0.0)


def classify_title_rubert(title: str):
    """Классифицирует заголовок новости с помощью модели Stage 21.

    Args:
        title: Текст заголовка.

    Returns:
        Кортеж (label, confidence) где label — "Положительный", "Негативный"
        или "Нейтральный", confidence — float от 0.0 до 1.0.
        При ошибке возвращает ("Нейтральный", None).
    """
    if not title or not title.strip():
        return "Нейтральный", None

    result = _classify_text(title)
    if result is None:
        return "Нейтральный", None
    return result


def analyze_title(title: str, lang: str):
    """Анализ заголовка с учётом языка.

    Returns:
        Кортеж (score, label_ru, confidence):
          - score — float -0.5/0.0/0.5, либо None при неподдерживаемом языке;
          - label_ru — читаемая метка, либо None при неподдерживаемом языке;
          - confidence — float 0..1 или None.
    """
    if not title or not title.strip():
        return 0.0, "Нейтральный", None

    if lang not in _SUPPORTED_LANGUAGES:
        logger.warning(
            "Skipping sentiment analysis: unsupported language '%s'. "
            "rubert-tiny2 supports only Russian.", lang,
        )
        return None, None, None

    result = _classify_text(title)
    if result is None:
        return 0.0, "Нейтральный", None
    label, confidence = result
    return label_to_score(label), label, confidence


def analyze_sentiment(text: str) -> str:
    """Универсальный анализ тональности через модель Stage 21.

    Возвращает читаемую метку: "Положительный", "Негативный" или "Нейтральный".
    """
    label, _ = classify_title_rubert(text)
    return label


def analyze_article_sentiment(text: str, lang: str):
    """Анализ тональности текста (обратная совместимость).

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
            "Skipping sentiment analysis: unsupported language '%s'. "
            "rubert-tiny2 supports only Russian.", lang,
        )
        return None, None

    result = _classify_text(text)
    if result is None:
        return 0.0, None
    label, confidence = result
    return label_to_score(label), confidence