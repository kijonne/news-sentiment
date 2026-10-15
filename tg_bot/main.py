import os
import asyncio
import aiohttp
import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command

logging.basicConfig(level=logging.INFO)

API_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
BACKEND_URL = os.getenv('BACKEND_URL')
TELEGRAM_CHAT_ID = os.getenv('TELEGRAM_CHAT_ID')

bot = Bot(token=API_TOKEN)
dp = Dispatcher()


@dp.message(Command('start'))
async def send_welcome(message: types.Message):
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📰 Последние новости", callback_data="recent_articles")],
        [InlineKeyboardButton(text="📊 Сводка дня", callback_data="daily_summary")],
        [InlineKeyboardButton(text="✍️ Написать поддержку", callback_data="support")],
        [InlineKeyboardButton(text="⚙️ Настройки", callback_data="settings")]
    ])
    await message.answer("Выберите действие:", reply_markup=keyboard)


@dp.callback_query(F.data == "recent_articles")
async def send_recent_articles(callback_query: types.CallbackQuery):
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{BACKEND_URL}/api/analytics/recent-articles?limit=5") as response:
                if response.status == 200:
                    data = await response.json()
                    
                    articles_list = []
                    for item in data:
                        # 1. Безопасно достаем имя СМИ (если source это словарь, берем ['name'], иначе саму строку)
                        source_data = item.get('source', 'СМИ')
                        source_name = source_data.get('name', 'СМИ') if isinstance(source_data, dict) else source_data
                        
                        # 2. Безопасно достаем заголовок и ссылку
                        title = item.get('title', 'Без заголовка')
                        url = item.get('url', item.get('link', '#'))
                        
                        # 3. Красиво форматируем тональность
                        sentiment = item.get('sentiment_label')
                        if not sentiment or sentiment == "None":
                            sentiment_text = "⚪ Не определена"
                        elif sentiment.lower() == "negative" or sentiment == "Негативный":
                            sentiment_text = "🔴 Негативный"
                        elif sentiment.lower() == "positive" or sentiment == "Положительный":
                            sentiment_text = "🟢 Положительный"
                        else:
                            sentiment_text = "🟡 Нейтральный"
                            
                        # Собираем красивую HTML-карточку
                        card = (
                            f"<b>📌 {source_name}</b>\n"
                            f"👉 <a href='{url}'>{title}</a>\n"
                            f"📊 Тональность: {sentiment_text}"
                        )
                        articles_list.append(card)

                    if articles_list:
                        response_text = "\n\n" + "\n\n═══════════════════════\n\n".join(articles_list)
                        await callback_query.message.answer(response_text, parse_mode="HTML", disable_web_page_preview=True)
                    else:
                        await callback_query.message.answer("Нет доступных статей.")
                else:
                    await callback_query.message.answer("Не удалось связаться с сервером новостей.")
    except Exception:
        await callback_query.message.answer("Не удалось связаться с сервером новостей.")
    await callback_query.answer()


@dp.callback_query(F.data == "daily_summary")
async def send_daily_summary(callback_query: types.CallbackQuery):
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{BACKEND_URL}/api/analytics/summary?days=1") as response:
                if response.status == 200:
                    data = await response.json()
                    current_index = data.get('currentIndex', data.get('current_index', 0))
                    dist = data.get('sentimentDistribution', {}) or data.get('sentiment_distribution', {})
                    
                    positive_pct = dist.get('positive', dist.get('Положительные', 0))
                    negative_pct = dist.get('negative', dist.get('Негативные', 0))
                    neutral_pct = dist.get('neutral', dist.get('Нейтральные', 0))
                    
                    summary = (
                        f"📈 <b>Сводка настроений СМИ за 24 часа:</b>\n"
                        f"Текущий индекс: {current_index}\n"
                        f"• Положительные: {positive_pct}%\n"
                        f"• Негативные: {negative_pct}%\n"
                        f"• Нейтральные: {neutral_pct}%"
                    )
                    await callback_query.message.answer(summary, parse_mode="HTML")
                else:
                    await callback_query.message.answer("Не удалось связаться с сервером новостей.")
    except Exception:
        await callback_query.message.answer("Не удалось связаться с сервером новостей.")
    await callback_query.answer()


@dp.callback_query(F.data == "support")
async def send_support(callback_query: types.CallbackQuery):
    await callback_query.message.answer(
        "Чтобы отправить сообщение в поддержку, напишите команду в формате:\n"
        "<code>/support Текст вашего сообщения</code>", 
        parse_mode="HTML"
    )
    await callback_query.answer()


@dp.callback_query(F.data == "settings")
async def send_settings(callback_query: types.CallbackQuery):
    try:
        await callback_query.message.answer(
            "⚙️ Настройки профиля MoodNews\n"
            "Уведомления о безопасности: Активны\n"
            "Ежедневная сводка: 19:00",
            parse_mode="HTML"
        )
    except Exception:
        await callback_query.message.answer("Не удалось загрузить настройки.")
    await callback_query.answer()


@dp.message(F.text.startswith("/support"))
async def send_support_message(message: types.Message):
    user_text = message.text.replace("/support", "").strip()
    
    if not user_text:
        await message.answer("Вы отправили пустую команду. Напишите текст после слова /support.")
        return

    if TELEGRAM_CHAT_ID:
        try:
            username = message.from_user.username or "без_имени"
            await bot.send_message(
                TELEGRAM_CHAT_ID, 
                f"🔔 <b>Новое обращение в поддержку!</b>\nПользователь: @{username}\nТекст: {user_text}",
                parse_mode="HTML"
            )
            await message.answer("Спасибо за сообщение! Мы скоро свяжемся с вами.")
        except Exception:
            await message.answer("Ошибка отправки. Проверьте правильность TELEGRAM_CHAT_ID в настройках сервера.")
    else:
        await message.answer("Служба поддержки временно недоступна (не настроен CHAT_ID).")


async def main():
    print("Робот MoodNews успешно запущен по канонам aiogram 3.x!")
    await dp.start_polling(bot)


if __name__ == '__main__':
    asyncio.run(main())