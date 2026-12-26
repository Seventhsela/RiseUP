from aiogram import Router
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext

from database.db import Database
from keyboards.menus import settings_inline, main_menu
from config import Settings

router = Router()

class SettingsFSM(StatesGroup):
    waiting_position = State()
    waiting_level = State()

def is_admin(obj, settings: Settings) -> bool:
    uname = (obj.from_user.username or "").strip()
    return f"@{uname}" == settings.admin_username

@router.message(lambda m: m.text == "⚙️ Настройки")
async def settings_show(message: Message, db: Database):
    s = await db.get_settings(message.from_user.id)
    notif = bool(s["notifications"])
    text = (
        "⚙️ *Твои настройки:*\n"
        f"📍 Position: {s['position']}\n"
        f"🏆 Level: {s['level']}\n"
        f"🔔 Notifications: {'ON' if notif else 'OFF'}\n"
    )
    await message.answer(text, parse_mode="Markdown", reply_markup=settings_inline(notif))

@router.callback_query(lambda c: c.data.startswith("set:"))
async def settings_actions(call: CallbackQuery, state: FSMContext, db: Database):
    action = call.data.split(":")[1]

    if action == "position":
        await state.set_state(SettingsFSM.waiting_position)
        await call.message.answer("📍 Напиши позицию (например: Forward / Midfielder / Defender / GK).")
    elif action == "level":
        await state.set_state(SettingsFSM.waiting_level)
        await call.message.answer("🏆 Укажи уровень (Beginner / Intermediate / Advanced).")
    elif action == "notifications":
        s = await db.get_settings(call.from_user.id)
        new_val = 0 if s["notifications"] else 1
        await db.update_setting(call.from_user.id, "notifications", new_val)
        await call.message.answer(f"🔔 Notifications теперь: {'ON' if new_val else 'OFF'}")
    await call.answer()

@router.message(SettingsFSM.waiting_position)
async def save_position(message: Message, state: FSMContext, db: Database):
    pos = (message.text or "").strip()
    if len(pos) < 2:
        await message.answer("Слишком коротко. Попробуй ещё раз.")
        return
    await db.update_setting(message.from_user.id, "position", pos)
    await state.clear()
    await message.answer("✅ Position сохранена.")

@router.message(SettingsFSM.waiting_level)
async def save_level(message: Message, state: FSMContext, db: Database):
    lvl = (message.text or "").strip()
    if len(lvl) < 2:
        await message.answer("Слишком коротко. Попробуй ещё раз.")
        return
    await db.update_setting(message.from_user.id, "level", lvl)
    await state.clear()
    await message.answer("✅ Level сохранён.")
