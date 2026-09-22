import os
import aiohttp
from aiogram import Bot, Dispatcher, types
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command
from aiogram.utils import executor

API_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
BACKEND_URL = os.getenv('BACKEND_URL')

bot = Bot(token=API_TOKEN)
dp = Dispatcher()

@dp.message(Command('start'))
async def send_welcome(message: types.Message):
    keyboard = InlineKeyboardMarkup(resize_keyboard=True)
    keyboard.add(InlineKeyboardButton("📰 Последние новости", callback_data="recent_articles"))
    keyboard.add(InlineKeyboardButton("📊 Сводка дня", callback_data="daily_summary"))
    keyboard.add(InlineKeyboardButton("✍️ Написать поддержку", callback_data="support"))
    keyboard.add(InlineKeyboardButton("⚙️ Настройки", callback_data="settings"))
    await message.answer("Выберите действие:", reply_markup=keyboard)

@dp.callback_query_handler(lambda c: c.data == "recent_articles")
async def send_recent_articles(callback_query: types.CallbackQuery):
    async with aiohttp.ClientSession() as session:
        async with session.get(f"{BACKEND_URL}/analytics/recent-articles?limit=5") as response:
            data = await response.json()
            articles = "\n".join([f"<b>🔴 {item['source']}</b>\n👉 <a href='{item['link']}'>{item['title']}</a>\nТональность: {item['sentiment_label']}" for item in data])
            await callback_query.message.answer(articles, parse_mode="HTML")

@dp.callback_query_handler(lambda c: c.data == "daily_summary")
async def send_daily_summary(callback_query: types.CallbackQuery):
    async with aiohttp.ClientSession() as session:
        async with session.get(f"{BACKEND_URL}/analytics/summary?days=1") as response:
            data = await response.json()
            summary = f"Текущий индекс настроений: {data['currentIndex']}\n"
            summary += "\n".join([f"{label}: {percentage}%\n" for label, percentage in data['sentimentDistribution'].items()])
            await callback_query.message.answer(summary)

@dp.callback_query_handler(lambda c: c.data == "support")
async def send_support(callback_query: types.CallbackQuery):
    await callback_query.message.answer("Введите ваше сообщение для поддержки:")

@dp.message_handler(lambda m: m.text and m.text.startswith("/support"))
async def send_support_message(message: types.Message):
    TELEGRAM_CHAT_ID = os.getenv('TELEGRAM_CHAT_ID')
    await bot.send_message(TELEGRAM_CHAT_ID, f"Пользователь @{message.from_user.username} написал:\n{message.text}")
    await message.answer("Спасибо за сообщение! Мы скоро свяжемся с вами.")
