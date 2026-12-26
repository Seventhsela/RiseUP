from aiogram import Router
from aiogram.types import Message
from aiogram.filters import CommandStart

from config import Settings
from database.db import Database
from keyboards.menus import main_menu

router = Router()

def is_admin(message: Message, settings: Settings) -> bool:
    uname = (message.from_user.username or "").strip()
    return f"@{uname}" == settings.admin_username

@router.message(CommandStart())
async def cmd_start(message: Message, settings: Settings, db: Database):
    admin = is_admin(message, settings)
    role = "admin" if admin else "player"

    await db.upsert_user(
        tg_id=message.from_user.id,
        username=message.from_user.username,
        full_name=message.from_user.full_name,
        role=role,
    )
    await db.ensure_stats_row(message.from_user.id)
    await db.ensure_settings_row(message.from_user.id)

    welcome_text = (
        "⚽ *Добро пожаловать в RiseUP Football Assistant!*\n\n"
        "Если ты здесь — значит, тебе важно расти как игроку. Это уже сильный старт 💪\n\n"
        "Football Assistant — твой футбольный помощник:\n"
        "• техника и упражнения\n"
        "• дисциплина и мотивация\n"
        "• расписание тренировок\n"
        "• статистика и прогресс\n\n"
        "Выбери раздел в меню 👇"
    )

    await message.answer(welcome_text, parse_mode="Markdown", reply_markup=main_menu(admin))

