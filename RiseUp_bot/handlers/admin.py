from aiogram import Router
from aiogram.types import Message
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext

from config import Settings
from database.db import Database
from keyboards.menus import admin_panel, main_menu

router = Router()

class AddSessionFSM(StatesGroup):
    waiting_for_data = State()

class BroadcastFSM(StatesGroup):
    waiting_for_text = State()

def is_admin(message: Message, settings: Settings) -> bool:
    uname = (message.from_user.username or "").strip()
    return f"@{uname}" == settings.admin_username

@router.message(lambda m: m.text == "🛠 Админ-панель")
async def admin_entry(message: Message, settings: Settings):
    if not is_admin(message, settings):
        await message.answer("⛔ У тебя нет доступа к админ-панели.")
        return
    await message.answer("🛠 Админ-панель", reply_markup=admin_panel())

@router.message(lambda m: m.text == "🏁 В меню")
async def back_to_menu(message: Message, settings: Settings, state: FSMContext):
    await state.update_data(ai_mode=False)  # выключаем AI-mode при выходе
    await message.answer("Главное меню 👇", reply_markup=main_menu(is_admin(message, settings)))

@router.message(lambda m: m.text == "➕ Добавить тренировку")
async def add_session_start(message: Message, settings: Settings, state: FSMContext):
    if not is_admin(message, settings):
        await message.answer("⛔ Нет доступа.")
        return
    await state.set_state(AddSessionFSM.waiting_for_data)
    await message.answer(
        "Введи тренировку в формате:\n"
        "`YYYY-MM-DD HH:MM | Location | Focus`\n\n"
        "Пример:\n"
        "`2025-02-10 18:00 | Central Stadium | Dribbling & Finishing`",
        parse_mode="Markdown"
    )

@router.message(AddSessionFSM.waiting_for_data)
async def add_session_save(message: Message, settings: Settings, db: Database, state: FSMContext):
    if not is_admin(message, settings):
        await state.clear()
        await message.answer("⛔ Нет доступа.")
        return

    try:
        parts = [p.strip() for p in message.text.split("|")]
        dt = parts[0]
        location = parts[1]
        focus = parts[2]
        date, time = dt.split()
    except Exception:
        await message.answer("❗ Неверный формат. Попробуй ещё раз по примеру.")
        return

    sid = await db.add_session(date, time, location, focus, created_by_tg_id=message.from_user.id)
    await state.clear()
    await message.answer(f"✅ Тренировка добавлена (ID: {sid}).", reply_markup=admin_panel())

@router.message(lambda m: m.text == "📢 Рассылка")
async def broadcast_start(message: Message, settings: Settings, state: FSMContext):
    if not is_admin(message, settings):
        await message.answer("⛔ Нет доступа.")
        return
    await state.set_state(BroadcastFSM.waiting_for_text)
    await message.answer("Напиши текст рассылки одним сообщением:")

@router.message(BroadcastFSM.waiting_for_text)
async def broadcast_send(message: Message, settings: Settings, db: Database, state: FSMContext, bot):
    if not is_admin(message, settings):
        await state.clear()
        await message.answer("⛔ Нет доступа.")
        return

    users = await db.list_users(limit=200)
    text = message.text
    sent = 0
    failed = 0

    for u in users:
        try:
            await bot.send_message(u["tg_id"], f"📢 Сообщение от клуба:\n\n{text}")
            sent += 1
        except Exception:
            failed += 1

    await state.clear()
    await message.answer(f"✅ Рассылка завершена. Sent: {sent}, Failed: {failed}", reply_markup=admin_panel())

@router.message(lambda m: m.text == "📊 Отчёт по игрокам")
async def report(message: Message, settings: Settings, db: Database):
    if not is_admin(message, settings):
        await message.answer("⛔ Нет доступа.")
        return

    users = await db.list_users(limit=50)
    lines = ["📊 *Отчёт по пользователям (последние 50)*", ""]
    for u in users:
        uname = f"@{u['username']}" if u["username"] else "(no username)"
        lines.append(f"- {u['full_name']} — {uname} — role: {u['role']}")
    await message.answer("\n".join(lines), parse_mode="Markdown", reply_markup=admin_panel())

