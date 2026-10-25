"""Unit tests for sentiment analysis service.

Uses mocked model inference — no HuggingFace download or GPU required.
"""

import pytest
from unittest.mock import patch, MagicMock

from app.services import sentiment


# ── Mock helpers ──────────────────────────────────────────────

def _mock_pipeline_result(label, score):
    """Return a mock pipeline that returns [{label, score}]."""
    def _pipe(text):
        return [{"label": label, "score": score}]
    return _pipe


# ── Label mapping tests ───────────────────────────────────────

@pytest.mark.parametrize("raw,expected", [
    ("LABEL_0", "Негативный"),
    ("LABEL_1", "Нейтральный"),
    ("LABEL_2", "Положительный"),
    ("positive", "Положительный"),
    ("negative", "Негативный"),
    ("neutral", "Нейтральный"),
    ("unknown", "Нейтральный"),
])
def test_label_mapping(raw, expected):
    assert sentiment._LABEL_MAP.get(raw.lower(), "Нейтральный") == expected


# ── Empty / None input ────────────────────────────────────────

def test_classify_empty_returns_neutral():
    label, confidence = sentiment.classify_title_rubert("")
    assert label == "Нейтральный"
    assert confidence is None


def test_classify_whitespace_returns_neutral():
    label, confidence = sentiment.classify_title_rubert("   \n\t  ")
    assert label == "Нейтральный"
    assert confidence is None


def test_analyze_empty_returns_neutral():
    label = sentiment.analyze_sentiment("")
    assert label == "Нейтральный"


# ── Successful inference ──────────────────────────────────────

@patch("app.services.sentiment._get_rubert_pipeline")
def test_classify_positive(mock_pipe):
    mock_pipe.return_value = _mock_pipeline_result("LABEL_2", 0.92)
    label, confidence = sentiment.classify_title_rubert("Хорошие новости!")
    assert label == "Положительный"
    assert confidence == 0.92


@patch("app.services.sentiment._get_rubert_pipeline")
def test_classify_negative(mock_pipe):
    mock_pipe.return_value = _mock_pipeline_result("LABEL_0", 0.88)
    label, confidence = sentiment.classify_title_rubert("Ужасная ситуация")
    assert label == "Негативный"
    assert confidence == 0.88


@patch("app.services.sentiment._get_rubert_pipeline")
def test_classify_neutral(mock_pipe):
    mock_pipe.return_value = _mock_pipeline_result("LABEL_1", 0.75)
    label, confidence = sentiment.classify_title_rubert("Сегодня дождь")
    assert label == "Нейтральный"
    assert confidence == 0.75


# ── Inference failure ─────────────────────────────────────────

@patch("app.services.sentiment._get_rubert_pipeline")
def test_classify_inference_failure_returns_neutral_none(mock_pipe):
    mock_pipe.side_effect = RuntimeError("Model not loaded")
    label, confidence = sentiment.classify_title_rubert("any text")
    assert label == "Нейтральный"
    assert confidence is None


# ── Language support ──────────────────────────────────────────

@patch("app.services.sentiment._get_rubert_pipeline")
def test_unsupported_language_returns_none(mock_pipe):
    """English text must NOT be analyzed by the Russian model."""
    score, confidence = sentiment.analyze_article_sentiment("Breaking news", "en")
    assert score is None
    assert confidence is None
    mock_pipe.assert_not_called()


@patch("app.services.sentiment._get_rubert_pipeline")
def test_russian_text_analyzed(mock_pipe):
    mock_pipe.return_value = _mock_pipeline_result("LABEL_2", 0.95)
    score, confidence = sentiment.analyze_article_sentiment("Хорошие новости", "ru")
    assert score == 0.5
    assert confidence == 0.95
    mock_pipe.assert_called_once()


@patch("app.services.sentiment._get_rubert_pipeline")
def test_negative_russian_score(mock_pipe):
    mock_pipe.return_value = _mock_pipeline_result("LABEL_0", 0.80)
    score, confidence = sentiment.analyze_article_sentiment("Плохие новости", "ru")
    assert score == -0.5
    assert confidence == 0.80


@patch("app.services.sentiment._get_rubert_pipeline")
def test_neutral_russian_score(mock_pipe):
    mock_pipe.return_value = _mock_pipeline_result("LABEL_1", 0.70)
    score, confidence = sentiment.analyze_article_sentiment("Новость", "ru")
    assert score == 0.0
    assert confidence == 0.70


# ── Score semantics preserved ─────────────────────────────────

def test_score_range():
    """Verify all possible scores stay within [-1.0, 1.0]."""
    for label, expected in sentiment._LABEL_TO_SCORE.items():
        assert -1.0 <= expected <= 1.0


# ── Text truncation ───────────────────────────────────────────

@patch("app.services.sentiment._get_rubert_pipeline")
def test_long_text_truncated(mock_pipe):
    """Text longer than 512 chars must be truncated before inference."""
    mock_pipe.return_value = _mock_pipeline_result("LABEL_1", 0.8)
    long_text = "A" * 2000
    sentiment.classify_title_rubert(long_text)
    # The pipeline should have been called with <= 512 chars
    called_arg = mock_pipe.return_value.call_args[0][0]
    assert len(called_arg) <= 512