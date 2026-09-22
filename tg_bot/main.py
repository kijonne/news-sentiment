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
    keyboard = InlineKeyboardMarkup()
    keyboard.add(InlineKeyboardButton("Последние новости", callback_data="recent_articles"))
    keyboard.add(InlineKeyboardButton("Сводка дня", callback_data="daily_summary"))
    keyboard.add(InlineKeyboardButton("Написать поддержку", callback_data="support"))
    keyboard.add(InlineKeyboardButton("Настройки", callback_data="settings"))
    await message.answer("Выберите действие:", reply_markup=keyboard)

@dp.callback_query_handler(lambda c: c.data == "recent_articles")
async def send_recent_articles(callback_query: types.CallbackQuery):
    async with aiohttp.ClientSession() as session:
        async with session.get(f"{BACKEND_URL}/analytics/recent-articles?limit=5") as response:
            data = await response.json()
            articles = "\n".join([f"{item['title']} - {item['link']}" for item in data])
            await callback_query.message.answer(articles)

if __name__ == '__main__':
    executor.start_polling(dp, skip_updates=True)
