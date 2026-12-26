from aiogram import Router
from aiogram.types import Message, CallbackQuery

from database.db import Database
from keyboards.menus import stats_inline, main_menu
from config import Settings

router = Router()

def is_admin(obj, settings: Settings) -> bool:
    uname = (obj.from_user.username or "").strip()
    return f"@{uname}" == settings.admin_username

@router.message(lambda m: m.text == "📊 Моя статистика")
async def stats_show(message: Message, db: Database):
    s = await db.get_stats(message.from_user.id)
    text = (
        "📊 *Твоя статистика*\n"
        f"🏋️ Тренировки: {s['trainings']}\n"
        f"⚽ Голы: {s['goals']}\n"
        f"🎯 Ассисты: {s['assists']}\n"
    )
    await message.answer(text, parse_mode="Markdown", reply_markup=stats_inline())

@router.callback_query(lambda c: c.data.startswith("stat:"))
async def stats_update(call: CallbackQuery, db: Database, settings: Settings):
    _, field, delta = call.data.split(":")
    await db.inc_stat(call.from_user.id, field, int(delta))

    s = await db.get_stats(call.from_user.id)
    text = (
        "✅ Обновлено.\n\n"
        "📊 *Твоя статистика*\n"
        f"🏋️ Тренировки: {s['trainings']}\n"
        f"⚽ Голы: {s['goals']}\n"
        f"🎯 Ассисты: {s['assists']}\n"
    )
    await call.message.answer(text, parse_mode="Markdown", reply_markup=main_menu(is_admin(call, settings)))
    await call.answer()
