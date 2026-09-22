import os
from aiogram import Bot, Dispatcher
from aiogram.utils import executor

from tg_bot.handlers import dp

API_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')

bot = Bot(token=API_TOKEN)
dp = Dispatcher()

if __name__ == '__main__':
    executor.start_polling(dp, skip_updates=True)
