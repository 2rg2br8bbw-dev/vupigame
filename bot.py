import os, asyncio
from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart
from aiogram.types import Message, WebAppInfo, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

TOKEN = os.getenv("BOT_TOKEN")
APP_URL = os.getenv("APP_URL", "").rstrip("/")
dp = Dispatcher()

@dp.message(CommandStart())
async def start(message: Message):
    if not APP_URL:
        await message.answer("VUPIGAME ещё настраивается. Попробуй немного позже.")
        return
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎮 Открыть VUPIGAME", web_app=WebAppInfo(url=APP_URL))]
    ])
    await message.answer(
        "🎁 <b>Добро пожаловать в VUPIGAME!</b>\n\n"
        "Играй, собирай виртуальные подарки и улучшай коллекцию.\n"
        "На старте используются только бесплатные демо-монеты.",
        reply_markup=kb
    )

async def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN is missing")
    bot = Bot(TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
