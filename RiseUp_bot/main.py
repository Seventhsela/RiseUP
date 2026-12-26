import asyncio
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.fsm.storage.memory import MemoryStorage

from config import get_settings
from database.db import Database

from handlers import start, ai_coach, schedule, stats, motivation, goals, settings as settings_handler, admin

async def main():
    s = get_settings()

    bot = Bot(token=s.bot_token, default=DefaultBotProperties(parse_mode="HTML"))
    dp = Dispatcher(storage=MemoryStorage())

    db = Database(s.db_path)
    await db.init()

    # dependencies
    dp["settings"] = s
    dp["db"] = db

    # routers
    dp.include_router(start.router)
    dp.include_router(admin.router)
    dp.include_router(schedule.router)
    dp.include_router(stats.router)
    dp.include_router(motivation.router)
    dp.include_router(goals.router)
    dp.include_router(settings_handler.router)
    dp.include_router(ai_coach.router)

    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())

