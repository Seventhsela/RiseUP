from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

def main_menu(is_admin: bool) -> ReplyKeyboardMarkup:
    buttons = [
        [KeyboardButton(text="💬 AI-Тренер"), KeyboardButton(text="🗓 Расписание")],
        [KeyboardButton(text="📊 Моя статистика"), KeyboardButton(text="💪 Мотивация")],
        [KeyboardButton(text="🎯 Цели"), KeyboardButton(text="⚙️ Настройки")],
    ]
    if is_admin:
        buttons.append([KeyboardButton(text="🛠 Админ-панель")])
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)

def schedule_inline(session_id: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="✅ Буду", callback_data=f"att_yes:{session_id}")
    kb.button(text="❌ Не смогу", callback_data=f"att_no:{session_id}")
    kb.button(text="🏁 В меню", callback_data="go_menu")
    kb.adjust(2, 1)
    return kb.as_markup()

def stats_inline() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="+ 🏋️ Тренировка", callback_data="stat:trainings:+1")
    kb.button(text="+ ⚽ Гол", callback_data="stat:goals:+1")
    kb.button(text="+ 🎯 Ассист", callback_data="stat:assists:+1")
    kb.button(text="🏁 В меню", callback_data="go_menu")
    kb.adjust(2, 1, 1)
    return kb.as_markup()

def admin_panel() -> ReplyKeyboardMarkup:
    buttons = [
        [KeyboardButton(text="➕ Добавить тренировку"), KeyboardButton(text="📢 Рассылка")],
        [KeyboardButton(text="📊 Отчёт по игрокам"), KeyboardButton(text="🏁 В меню")],
    ]
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)

def goals_inline(goal_ids: list[int]) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for gid in goal_ids:
        kb.button(text=f"✅ Goal {gid} done", callback_data=f"goal_done:{gid}")
    kb.button(text="➕ Добавить цель", callback_data="goal_add")
    kb.button(text="🏁 В меню", callback_data="go_menu")
    kb.adjust(1)
    return kb.as_markup()

def settings_inline(notifications_on: bool) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="📍 Set position", callback_data="set:position")
    kb.button(text="🏆 Set level", callback_data="set:level")
    kb.button(text=("🔔 Notifications: ON" if notifications_on else "🔕 Notifications: OFF"),
              callback_data="set:notifications")
    kb.button(text="🏁 В меню", callback_data="go_menu")
    kb.adjust(2, 1, 1)
    return kb.as_markup()

