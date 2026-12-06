"""Тесты сервиса тональности (интеграция Stage 21).

Большинство тестов используют подставную (fake) модель и не требуют ни GPU,
ни 116-МБ checkpoint — они проверяют логику сервиса: mapping классов,
расчёт confidence, обработку пустого/длинного заголовка и ошибок inference.

Тест ``test_real_stage21_smoke`` дополнительно прогоняет реальную модель
Stage 21 и автоматически пропускается, если torch/transformers или сам
checkpoint недоступны.
"""

import types
from datetime import datetime

import pytest

from app.services import sentiment as S

torch = pytest.importorskip("torch")


class FakeTokenizer:
    def __init__(self):
        self.calls = []

    def __call__(self, text, truncation=True, max_length=256, return_tensors=None):
        self.calls.append(
            {"text": text, "max_length": max_length, "truncation": truncation}
        )
        return {"input_ids": torch.zeros((1, 1), dtype=torch.long)}


class FakeModel:
    def __init__(self, logits):
        self._logits = logits
        self.config = types.SimpleNamespace(
            id2label={0: "negative", 1: "neutral", 2: "positive"},
            label2id={"negative": 0, "neutral": 1, "positive": 2},
            num_labels=3,
        )

    def to(self, device):
        return self

    def eval(self):
        return self

    def __call__(self, **kwargs):
        return types.SimpleNamespace(logits=torch.tensor([self._logits]))


def _patch(monkeypatch, logits):
    tok = FakeTokenizer()
    model = FakeModel(logits)
    monkeypatch.setattr(
        S,
        "_load_model",
        lambda: (tok, model, "cpu", ["Негативный", "Нейтральный", "Положительный"]),
    )
    return tok, model


@pytest.mark.parametrize(
    "logits,expected",
    [
        ([5.0, 0.1, 0.2], "Негативный"),
        ([0.1, 5.0, 0.2], "Нейтральный"),
        ([0.1, 0.2, 5.0], "Положительный"),
    ],
)
def test_mapping_each_class(monkeypatch, logits, expected):
    _patch(monkeypatch, logits)
    label, conf = S.classify_title_rubert("Любой заголовок")
    assert label == expected
    assert 0.0 <= conf <= 1.0


def test_confidence_is_softmax_probability(monkeypatch):
    logits = [1.0, 2.0, 3.0]
    _patch(monkeypatch, logits)
    _, conf = S.classify_title_rubert("t")
    probs = torch.softmax(torch.tensor([logits]), dim=-1)[0]
    assert conf == pytest.approx(float(probs[2]), rel=1e-5)


def test_empty_title_skips_model(monkeypatch):
    tok, _ = _patch(monkeypatch, [1.0, 2.0, 3.0])
    label, conf = S.classify_title_rubert("   ")
    assert (label, conf) == ("Нейтральный", None)
    assert tok.calls == [], "модель не должна вызываться для пустого заголовка"


def test_long_title_truncated_to_max_length(monkeypatch):
    tok, _ = _patch(monkeypatch, [1.0, 2.0, 3.0])
    S.classify_title_rubert("слово " * 500)
    assert tok.calls, "токенизатор должен быть вызван"
    assert tok.calls[-1]["max_length"] == 256
    assert tok.calls[-1]["truncation"] is True


def test_inference_error_returns_neutral(monkeypatch):
    class BoomModel:
        config = types.SimpleNamespace(
            id2label={0: "negative", 1: "neutral", 2: "positive"}, num_labels=3
        )

        def to(self, device):
            return self

        def eval(self):
            return self

        def __call__(self, **kwargs):
            raise RuntimeError("boom")

    monkeypatch.setattr(
        S,
        "_load_model",
        lambda: (
            FakeTokenizer(),
            BoomModel(),
            "cpu",
            ["Негативный", "Нейтральный", "Положительный"],
        ),
    )
    label, conf = S.classify_title_rubert("t")
    assert (label, conf) == ("Нейтральный", None)


def test_label_to_score():
    assert S.label_to_score("Положительный") == 0.5
    assert S.label_to_score("Негативный") == -0.5
    assert S.label_to_score("Нейтральный") == 0.0


def test_analyze_title_unsupported_language(monkeypatch):
    tok, _ = _patch(monkeypatch, [1.0, 2.0, 3.0])
    score, label, conf = S.analyze_title("Some english text", "en")
    assert (score, label, conf) == (None, None, None)
    assert tok.calls == [], "для неподдерживаемого языка модель не вызывается"


def test_analyze_title_consistent_label_and_score(monkeypatch):
    _patch(monkeypatch, [0.1, 0.2, 5.0])
    score, label, conf = S.analyze_title("Отличная новость", "ru")
    assert label == "Положительный"
    assert score == 0.5
    assert 0.0 <= conf <= 1.0


def test_real_stage21_smoke():
    """Реальная модель Stage 21: загрузка + предсказание (skip, если недоступно)."""
    model_dir = S._resolve_model_dir()
    if not (model_dir / "config.json").exists():
        pytest.skip(f"Stage 21 checkpoint не найден: {model_dir}")

    # Сбрасываем кэш, чтобы гарантированно загрузить реальную модель.
    S._MODEL = None
    S._MODEL_FAILED = False
    try:
        label, conf = S.classify_title_rubert(
            "Российские ученые разработали новое уникальное лекарство "
            "и победили болезнь"
        )
        assert label in {"Положительный", "Негативный", "Нейтральный"}
        assert conf is None or 0.0 <= conf <= 1.0
    finally:
        S._MODEL = None
        S._MODEL_FAILED = False


@pytest.mark.asyncio
async def test_save_sentiment_analysis_marks_previous_not_current():
    """Сохранение результата: повторный анализ не оставляет две «current» записи."""
    import uuid

    from sqlalchemy import select

    from app.database import AsyncSessionLocal
    from app.models import Article, NewsSource, SentimentAnalysis, SentimentLabel
    from app.services.scraper import _save_sentiment_analysis

    async with AsyncSessionLocal() as db:
        source = NewsSource(
            name=f"src-{uuid.uuid4().hex}",
            url=f"https://example.test/{uuid.uuid4().hex}",
            language="ru",
            is_active=True,
        )
        db.add(source)
        await db.flush()
        article = Article(
            title="Тестовая новость",
            url=f"https://example.test/a/{uuid.uuid4().hex}",
            published_at=datetime.utcnow(),
            source_id=source.id,
        )
        db.add(article)
        await db.flush()
        article_id = article.id

        await _save_sentiment_analysis(
            db, article_id, None, "stage21", "1.0",
            0.5, SentimentLabel.POSITIVE, 0.9,
        )
        await _save_sentiment_analysis(
            db, article_id, None, "stage21", "1.0",
            -0.5, SentimentLabel.NEGATIVE, 0.8,
        )
        await db.commit()

        rows = (
            await db.execute(
                select(SentimentAnalysis).where(
                    SentimentAnalysis.article_id == article_id
                )
            )
        ).scalars().all()

    assert len(rows) == 2, "должны сохраниться обе записи анализа"
    current = [r for r in rows if r.is_current]
    assert len(current) == 1, "только одна запись должна быть current"
    assert current[0].sentiment_label == SentimentLabel.NEGATIVE
    assert current[0].sentiment_score == -0.5