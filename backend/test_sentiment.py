# backend/test_sentiment.py
import time
from app.services.sentiment import analyze_sentiment

print("⏳ Запуск модели и анализ тестовых фраз...")

# Специально подбираем фразы с тремя разными окрасками
tests = [
    "Российские ученые разработали новое уникальное лекарство и победили болезнь", # Позитив
    "Цены на бензин резко выросли, а инфляция побила исторический рекорд",         # Негатив
    "Завтра в Москве ожидается переменная облачность и до 15 градусов тепла"       # Нейтрал
]

for phrase in tests:
    start_time = time.time()
    result = analyze_sentiment(phrase)
    end_time = time.time()
    print(f"\nТекст: {phrase}")
    print(f"🤖 Ответ ИИ: {result} (Время анализа: {end_time - start_time:.3f} сек)")
