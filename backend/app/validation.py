"""Валидация пользовательского ввода (публикации и комментарии).

Защита «в глубину»: ORM (SQLAlchemy) уже использует параметризованные
запросы, поэтому SQL-инъекции не выполняются, но мы дополнительно
отсекаем очевидно вредоносные конструкции и бессмысленные заголовки,
чтобы не пропускать мусор в базу и не хранить потенциально опасный HTML.
"""

import re
from urllib.parse import urlparse

# Признаки попытки внедрить разметку/скрипт или SQL-конструкцию.
_DANGEROUS_PATTERNS = [
    re.compile(r"<\s*script", re.IGNORECASE),
    re.compile(r"<\s*iframe", re.IGNORECASE),
    re.compile(r"javascript\s*:", re.IGNORECASE),
    re.compile(r"\bon(?:error|load|click|mouseover|focus|submit|input)\s*=", re.IGNORECASE),
    re.compile(r"\bunion\b[\s\S]+\bselect\b", re.IGNORECASE),
    re.compile(r"'\s*or\s*'?\w+'?\s*=\s*'?\w+", re.IGNORECASE),
    re.compile(r";\s*(?:drop|alter|truncate|delete|insert|update)\b", re.IGNORECASE),
]

# Буквы (латиница + кириллица) для проверки осмысленности.
_LETTER_RE = re.compile(r"[A-Za-zА-Яа-яЁё]")


def contains_dangerous(value: str) -> bool:
    """True, если строка содержит потенциально опасную конструкцию."""
    if not value:
        return False
    return any(pattern.search(value) for pattern in _DANGEROUS_PATTERNS)


def meaningful_letter_count(value: str) -> int:
    """Количество букв в строке (без учёта регистра)."""
    return len(_LETTER_RE.findall(value or ""))


def is_meaningless_title(title: str) -> bool:
    """True, если заголовок выглядит как заглушка/мусор.

    Считаем заголовок бессмысленным, если:
    - в нём меньше 3 букв;
    - он состоит из одного повторяющегося символа («aaaa», «1111», «...»).
    """
    text = (title or "").strip()
    if meaningful_letter_count(text) < 3:
        return True
    if len(set(text.lower())) <= 1:
        return True
    return False


def is_valid_http_url(value: str) -> bool:
    """True, только если строка — абсолютный http(s)-URL с хостом.

    Отклоняет ``javascript:``, ``data:``, ``file:`` и любые иные схемы,
    а также относительные/пустые значения. Используется для внешних веб-ссылок
    (RSS-источники, ссылки на новости), которые отображаются как ``href``.
    """
    if not value or not isinstance(value, str):
        return False
    try:
        parsed = urlparse(value.strip())
    except Exception:
        return False
    if parsed.scheme not in ("http", "https"):
        return False
    if not parsed.netloc:
        return False
    return True