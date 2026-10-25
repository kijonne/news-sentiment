"""Run sentiment unit tests without pytest — uses unittest.mock only."""

import sys
import os
from unittest.mock import patch, MagicMock

# Add backend to path
backend_dir = os.path.join(os.path.dirname(__file__), "..", "backend")
sys.path.insert(0, os.path.abspath(backend_dir))

from app.services import sentiment


def _make_mock_pipe(label, score):
    """Create a mock that behaves like a transformers pipeline."""
    pipe = MagicMock()
    pipe.return_value = [{"label": label, "score": score}]
    return pipe


passed = 0
failed = 0


def check(name, condition, detail=""):
    global passed, failed
    if condition:
        passed += 1
        print(f"  PASS  {name}")
    else:
        failed += 1
        print(f"  FAIL  {name}  {detail}")


# ── Label mapping ─────────────────────────────────────────────

check("LABEL_0 → Негативный",
      sentiment._LABEL_MAP.get("label_0", "Нейтральный") == "Негативный")
check("LABEL_1 → Нейтральный",
      sentiment._LABEL_MAP.get("label_1", "Нейтральный") == "Нейтральный")
check("LABEL_2 → Положительный",
      sentiment._LABEL_MAP.get("label_2", "Нейтральный") == "Положительный")
check("positive → Положительный",
      sentiment._LABEL_MAP.get("positive", "Нейтральный") == "Положительный")
check("negative → Негативный",
      sentiment._LABEL_MAP.get("negative", "Нейтральный") == "Негативный")
check("neutral → Нейтральный",
      sentiment._LABEL_MAP.get("neutral", "Нейтральный") == "Нейтральный")
check("unknown → Нейтральный",
      sentiment._LABEL_MAP.get("unknown", "Нейтральный") == "Нейтральный")


# ── Empty / None input ────────────────────────────────────────

label, conf = sentiment.classify_title_rubert("")
check("empty title → Нейтральный", label == "Нейтральный")
check("empty title → confidence None", conf is None)

label, conf = sentiment.classify_title_rubert("   \n\t  ")
check("whitespace → Нейтральный", label == "Нейтральный")
check("whitespace → confidence None", conf is None)

label = sentiment.analyze_sentiment("")
check("analyze_sentiment empty → Нейтральный", label == "Нейтральный")


# ── Successful inference ──────────────────────────────────────

with patch("app.services.sentiment._get_rubert_pipeline") as mock_pipe_fn:
    mock_pipe_fn.return_value = _make_mock_pipe("LABEL_2", 0.92)
    label, conf = sentiment.classify_title_rubert("Хорошие новости!")
    check("positive inference label", label == "Положительный")
    check("positive inference confidence", conf == 0.92)

with patch("app.services.sentiment._get_rubert_pipeline") as mock_pipe_fn:
    mock_pipe_fn.return_value = _make_mock_pipe("LABEL_0", 0.88)
    label, conf = sentiment.classify_title_rubert("Ужасная ситуация")
    check("negative inference label", label == "Негативный")
    check("negative inference confidence", conf == 0.88)

with patch("app.services.sentiment._get_rubert_pipeline") as mock_pipe_fn:
    mock_pipe_fn.return_value = _make_mock_pipe("LABEL_1", 0.75)
    label, conf = sentiment.classify_title_rubert("Сегодня дождь")
    check("neutral inference label", label == "Нейтральный")
    check("neutral inference confidence", conf == 0.75)


# ── Inference failure ─────────────────────────────────────────

with patch("app.services.sentiment._get_rubert_pipeline") as mock_pipe_fn:
    mock_pipe_fn.side_effect = RuntimeError("Model not loaded")
    label, conf = sentiment.classify_title_rubert("any text")
    check("inference failure → Нейтральный", label == "Нейтральный")
    check("inference failure → confidence None", conf is None)


# ── Language support ──────────────────────────────────────────

with patch("app.services.sentiment._get_rubert_pipeline") as mock_pipe_fn:
    score, conf = sentiment.analyze_article_sentiment("Breaking news", "en")
    check("English → score None", score is None)
    check("English → confidence None", conf is None)
    check("English → model NOT called", not mock_pipe_fn.called)

with patch("app.services.sentiment._get_rubert_pipeline") as mock_pipe_fn:
    mock_pipe_fn.return_value = _make_mock_pipe("LABEL_2", 0.95)
    score, conf = sentiment.analyze_article_sentiment("Хорошие новости", "ru")
    check("Russian positive → score 0.5", score == 0.5)
    check("Russian positive → confidence 0.95", conf == 0.95)
    check("Russian → model called", mock_pipe_fn.called)

with patch("app.services.sentiment._get_rubert_pipeline") as mock_pipe_fn:
    mock_pipe_fn.return_value = _make_mock_pipe("LABEL_0", 0.80)
    score, conf = sentiment.analyze_article_sentiment("Плохие новости", "ru")
    check("Russian negative → score -0.5", score == -0.5)
    check("Russian negative → confidence 0.80", conf == 0.80)

with patch("app.services.sentiment._get_rubert_pipeline") as mock_pipe_fn:
    mock_pipe_fn.return_value = _make_mock_pipe("LABEL_1", 0.70)
    score, conf = sentiment.analyze_article_sentiment("Новость", "ru")
    check("Russian neutral → score 0.0", score == 0.0)
    check("Russian neutral → confidence 0.70", conf == 0.70)


# ── Score range ───────────────────────────────────────────────

for label, expected in sentiment._LABEL_TO_SCORE.items():
    check(f"score range for {label}", -1.0 <= expected <= 1.0)


# ── Text truncation ───────────────────────────────────────────

with patch("app.services.sentiment._get_rubert_pipeline") as mock_pipe_fn:
    mock_pipe_fn.return_value = _make_mock_pipe("LABEL_1", 0.8)
    long_text = "A" * 2000
    sentiment.classify_title_rubert(long_text)
    called_arg = mock_pipe_fn.return_value.call_args[0][0]
    check("long text truncated to ≤512", len(called_arg) <= 512)


# ── Summary ───────────────────────────────────────────────────

print(f"\n{'='*50}")
print(f"Results: {passed} passed, {failed} failed, {passed + failed} total")
print(f"{'='*50}")

if failed > 0:
    sys.exit(1)
else:
    print("All tests passed!")