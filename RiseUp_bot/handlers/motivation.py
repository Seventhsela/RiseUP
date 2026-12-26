from aiogram import Router
from aiogram.types import Message
from database.db import Database

router = Router()

@router.message(lambda m: m.text == "💪 Мотивация")
async def motivation(message: Message, db: Database):
    text = await db.get_random_motivation()
    await message.answer(f"💪 {text}")
