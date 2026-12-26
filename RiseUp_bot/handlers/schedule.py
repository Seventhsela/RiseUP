from aiogram import Router
from aiogram.types import Message, CallbackQuery

from database.db import Database
from keyboards.menus import schedule_inline, main_menu
from config import Settings

router = Router()

def is_admin(obj, settings: Settings) -> bool:
    uname = (obj.from_user.username or "").strip()
    return f"@{uname}" == settings.admin_username

@router.message(lambda m: m.text == "🗓 Расписание")
async def show_schedule(message: Message, db: Database):
    sessions = await db.get_upcoming_sessions(limit=5)
    if not sessions:
        await message.answer("Пока нет тренировок. Админ может добавить их в админ-панели.")
        return

    for s in sessions:
        text = (
            f"🗓 *Тренировка*\n"
            f"📅 {s['session_date']} {s['session_time']}\n"
            f"📍 {s['location']}\n"
            f"🎯 {s['focus_area']}\n"
        )
        await message.answer(text, parse_mode="Markdown", reply_markup=schedule_inline(s["session_id"]))

@router.callback_query(lambda c: c.data.startswith("att_"))
async def attendance_cb(call: CallbackQuery, db: Database, settings: Settings):
    action, rest = call.data.split(":", 1)
    session_id = int(rest)

    status = "yes" if action == "att_yes" else "no"
    await db.set_attendance(call.from_user.id, session_id, status)

    msg = "Отмечено: ✅ Буду" if status == "yes" else "Отмечено: ❌ Не смогу"
    await call.message.answer(msg, reply_markup=main_menu(is_admin(call, settings)))
    await call.answer()

@router.callback_query(lambda c: c.data == "go_menu")
async def go_menu_cb(call: CallbackQuery, settings: Settings):
    await call.message.answer("Главное меню 👇", reply_markup=main_menu(is_admin(call, settings)))
    await call.answer()
