from aiogram import Router
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext

from database.db import Database
from keyboards.menus import goals_inline, main_menu
from config import Settings

router = Router()

class GoalFSM(StatesGroup):
    waiting_for_goal_text = State()

def is_admin(obj, settings: Settings) -> bool:
    uname = (obj.from_user.username or "").strip()
    return f"@{uname}" == settings.admin_username

@router.message(lambda m: m.text == "🎯 Цели")
async def goals_show(message: Message, db: Database):
    goals = await db.get_active_goals(message.from_user.id, limit=5)
    if not goals:
        await message.answer(
            "🎯 У тебя пока нет активных целей.\n"
            "Нажми «Добавить цель» и запиши одну конкретную цель на неделю."
        )
        await message.answer("Выбери действие:", reply_markup=goals_inline([]))
        return

    lines = ["🎯 *Твои активные цели:*", ""]
    ids = []
    for g in goals:
        ids.append(g["goal_id"])
        lines.append(f"- ({g['goal_id']}) {g['goal_text']}")

    await message.answer("\n".join(lines), parse_mode="Markdown", reply_markup=goals_inline(ids))

@router.callback_query(lambda c: c.data == "goal_add")
async def goal_add_cb(call: CallbackQuery, state: FSMContext):
    await state.set_state(GoalFSM.waiting_for_goal_text)
    await call.message.answer("✍️ Напиши цель одним предложением (например: «100 ударов за неделю»).")
    await call.answer()

@router.message(GoalFSM.waiting_for_goal_text)
async def goal_save(message: Message, state: FSMContext, db: Database):
    text = (message.text or "").strip()
    if len(text) < 4:
        await message.answer("Слишком коротко. Попробуй ещё раз одной фразой.")
        return

    gid = await db.add_goal(message.from_user.id, text)
    await state.clear()
    await message.answer(f"✅ Цель добавлена (ID: {gid}). Теперь работаем 💪")

@router.callback_query(lambda c: c.data.startswith("goal_done:"))
async def goal_done_cb(call: CallbackQuery, db: Database, settings: Settings):
    goal_id = int(call.data.split(":")[1])
    await db.mark_goal_done(call.from_user.id, goal_id)
    await call.message.answer("✅ Отлично! Цель отмечена как выполненная.", reply_markup=main_menu(is_admin(call, settings)))
    await call.answer()
