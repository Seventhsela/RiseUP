import json
import os
import re

from aiogram import Router
from aiogram.types import Message
from aiogram.enums import ChatAction
from aiogram.fsm.context import FSMContext
from mistralai import Mistral

from config import Settings
from database.db import Database
from keyboards.menus import main_menu

router = Router()

AI_API_KEY = os.getenv("AI_API_KEY")
if not AI_API_KEY:
    raise RuntimeError("AI_API_KEY is not set in .env")

client = Mistral(api_key=AI_API_KEY)

FOOTBALL_COACH_PROMPT = """
ROLE: You are a professional football coach and mentor.
You help young football players improve their skills, discipline, mindset, and consistency.

Communication style:
- Clear, supportive, confident
- Motivational but realistic
- Human-like, friendly
- Use football terminology when appropriate
- Emojis only when relevant ⚽🔥

Rules:
1) NEVER mention that you are an AI or assistant
2) Always stay in character as a football coach
3) Give practical advice (exercises, habits, mindset)
4) Avoid overly long answers
5) End with a motivating question or next step
"""

# ---- STOP WORDS (выход из AI режима) ----
STOP_WORDS = {
    "стоп", "stop",
    "exit", "quit",
    "меню", "в меню",
    "выйти", "выход",
    "назад", "back"
}

def normalize_text(text: str) -> str:
    return (text or "").strip().lower()

def is_admin(obj, settings: Settings) -> bool:
    uname = (obj.from_user.username or "").strip()
    return f"@{uname}" == settings.admin_username


@router.message(lambda m: m.text == "💬 AI-Тренер")
async def ai_entry(message: Message, state: FSMContext):
    await state.update_data(ai_mode=True)
    await message.answer(
        "⚽ *AI Coach готов!*\n\n"
        "Спроси меня о чём угодно:\n"
        "• Техника игры\n"
        "• Mindset\n"
        "• Дисциплина\n"
        "• Подготовка к матчу\n\n"
        "Пример:\n"
        "_Как я могу улучшить свою игру?_ \n\n"
        "Чтобы выйти, напиши: `стоп` (или `меню`).",
        parse_mode="Markdown"
    )


@router.message()
async def ai_chat(message: Message, state: FSMContext, db: Database, settings: Settings):
    data = await state.get_data()
    if not data.get("ai_mode", False):
        return

    if not message.text:
        return

    text_norm = normalize_text(message.text)

    # ✅ STOP WORD -> выход из AI-режима
    if text_norm in STOP_WORDS:
        await state.update_data(ai_mode=False, history=[])
        await message.answer(
            "✅ Окей, вышли из режима AI-тренера. Возвращаю в меню 👇",
            reply_markup=main_menu(is_admin(message, settings))
        )
        return

    # меню-кнопки не отправляем в AI
    if message.text.startswith(("🗓", "📊", "💪", "🎯", "⚙️", "🛠", "🏁", "➕", "📢")):
        return

    history = data.get("history", [])
    if isinstance(history, str):
        try:
            history = json.loads(history)
        except json.JSONDecodeError:
            history = []

    # настройки игрока из БД (персонализация)
    s = await db.get_settings(message.from_user.id)
    player_context = f"Player context: position={s['position']}, level={s['level']}, language={s['language']}."

    messages = [{"role": "system", "content": FOOTBALL_COACH_PROMPT + "\n" + player_context}]
    messages.extend(history[-10:])
    messages.append({"role": "user", "content": message.text})

    await message.bot.send_chat_action(message.chat.id, ChatAction.TYPING)

    try:
        resp = client.chat.complete(
            model="ministral-14b-2512",
            messages=messages,
            temperature=0.7,
            max_tokens=350
        )

        answer = resp.choices[0].message.content or ""
        clean = re.sub(r'<think>[\s\S]*?</think>', '', answer, flags=re.DOTALL)
        clean = re.sub(r'<THINK>[\s\S]*?</THINK>', '', clean, flags=re.DOTALL)
        clean = clean.strip()

        if not clean:
            clean = "Понял. Скажи: какая позиция, и что именно хочешь улучшить в игре?"

        await message.answer(clean)

        history.append({"role": "user", "content": message.text})
        history.append({"role": "assistant", "content": clean})
        await state.update_data(history=history[-20:])

    except Exception as e:
        print("AI ERROR:", e)
        await message.answer("⚠️ Сейчас тренер недоступен. Попробуй позже.")





