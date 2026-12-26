from dataclasses import dataclass
import os
from dotenv import load_dotenv

load_dotenv()

@dataclass(frozen=True)
class Settings:
    bot_token: str
    admin_username: str
    db_path: str = "smartcoach.sqlite3"

def get_settings() -> Settings:
    token = os.getenv("BOT_TOKEN", "").strip()
    if not token:
        raise RuntimeError("BOT_TOKEN is missing. Put it into .env file.")

    admin_username = os.getenv("ADMIN_USERNAME", "@Timur_KonKay").strip()
    if not admin_username.startswith("@"):
        admin_username = "@" + admin_username

    return Settings(bot_token=token, admin_username=admin_username)
