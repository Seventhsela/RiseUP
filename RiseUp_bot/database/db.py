import aiosqlite
from typing import Optional, List, Dict, Any

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
  user_id INTEGER PRIMARY KEY,
  tg_id INTEGER UNIQUE NOT NULL,
  username TEXT,
  full_name TEXT,
  role TEXT NOT NULL DEFAULT 'player', -- 'player' or 'admin'
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sessions (
  session_id INTEGER PRIMARY KEY AUTOINCREMENT,
  session_date TEXT NOT NULL,          -- 'YYYY-MM-DD'
  session_time TEXT NOT NULL,          -- 'HH:MM'
  location TEXT NOT NULL,
  focus_area TEXT NOT NULL,
  created_by_tg_id INTEGER NOT NULL,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS attendance (
  att_id INTEGER PRIMARY KEY AUTOINCREMENT,
  tg_id INTEGER NOT NULL,
  session_id INTEGER NOT NULL,
  status TEXT NOT NULL,                -- 'yes' / 'no'
  updated_at TEXT NOT NULL,
  UNIQUE(tg_id, session_id),
  FOREIGN KEY(session_id) REFERENCES sessions(session_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS stats (
  tg_id INTEGER PRIMARY KEY,
  trainings INTEGER NOT NULL DEFAULT 0,
  goals INTEGER NOT NULL DEFAULT 0,
  assists INTEGER NOT NULL DEFAULT 0,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS motivation (
  msg_id INTEGER PRIMARY KEY AUTOINCREMENT,
  text TEXT NOT NULL,
  category TEXT NOT NULL DEFAULT 'general',
  added_by_tg_id INTEGER,
  created_at TEXT NOT NULL
);

-- NEW: user settings
CREATE TABLE IF NOT EXISTS user_settings (
  tg_id INTEGER PRIMARY KEY,
  position TEXT DEFAULT 'Not set',
  level TEXT DEFAULT 'Not set',
  language TEXT DEFAULT 'RU',
  notifications INTEGER DEFAULT 1, -- 1 on / 0 off
  updated_at TEXT NOT NULL
);

-- NEW: goals
CREATE TABLE IF NOT EXISTS goals (
  goal_id INTEGER PRIMARY KEY AUTOINCREMENT,
  tg_id INTEGER NOT NULL,
  goal_text TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'active', -- active / done
  created_at TEXT NOT NULL,
  FOREIGN KEY(tg_id) REFERENCES users(tg_id) ON DELETE CASCADE
);
"""

DEFAULT_MOTIVATION = [
    "Consistency beats motivation. Show up today.",
    "Small progress every day leads to big results.",
    "Train smart, recover well, repeat.",
    "Discipline is doing it even when you don't feel like it.",
]

class Database:
    def __init__(self, db_path: str):
        self.db_path = db_path

    async def init(self) -> None:
        async with aiosqlite.connect(self.db_path) as db:
            await db.executescript(SCHEMA_SQL)
            await db.commit()

        # Seed motivation
        async with aiosqlite.connect(self.db_path) as db:
            cur = await db.execute("SELECT COUNT(*) FROM motivation")
            (count,) = await cur.fetchone()
            await cur.close()
            if count == 0:
                for text in DEFAULT_MOTIVATION:
                    await db.execute(
                        "INSERT INTO motivation(text, category, added_by_tg_id, created_at) VALUES(?,?,?,datetime('now'))",
                        (text, "general", None),
                    )
                await db.commit()

    async def upsert_user(self, tg_id: int, username: Optional[str], full_name: str, role: str) -> None:
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                INSERT INTO users(tg_id, username, full_name, role, created_at)
                VALUES(?,?,?,?,datetime('now'))
                ON CONFLICT(tg_id) DO UPDATE SET
                  username=excluded.username,
                  full_name=excluded.full_name,
                  role=excluded.role
                """,
                (tg_id, username, full_name, role),
            )
            await db.commit()

    async def ensure_stats_row(self, tg_id: int) -> None:
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                INSERT INTO stats(tg_id, trainings, goals, assists, updated_at)
                VALUES(?,0,0,0,datetime('now'))
                ON CONFLICT(tg_id) DO NOTHING
                """,
                (tg_id,),
            )
            await db.commit()

    async def ensure_settings_row(self, tg_id: int) -> None:
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                INSERT INTO user_settings(tg_id, position, level, language, notifications, updated_at)
                VALUES(?, 'Not set', 'Not set', 'RU', 1, datetime('now'))
                ON CONFLICT(tg_id) DO NOTHING
                """,
                (tg_id,),
            )
            await db.commit()

    # ------------------ Sessions / Schedule ------------------

    async def add_session(self, date: str, time: str, location: str, focus: str, created_by_tg_id: int) -> int:
        async with aiosqlite.connect(self.db_path) as db:
            cur = await db.execute(
                """
                INSERT INTO sessions(session_date, session_time, location, focus_area, created_by_tg_id, created_at)
                VALUES(?,?,?,?,?,datetime('now'))
                """,
                (date, time, location, focus, created_by_tg_id),
            )
            await db.commit()
            return cur.lastrowid

    async def get_upcoming_sessions(self, limit: int = 5) -> List[Dict[str, Any]]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cur = await db.execute(
                """
                SELECT * FROM sessions
                ORDER BY session_date ASC, session_time ASC
                LIMIT ?
                """,
                (limit,),
            )
            rows = await cur.fetchall()
            await cur.close()
            return [dict(r) for r in rows]

    async def set_attendance(self, tg_id: int, session_id: int, status: str) -> None:
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                INSERT INTO attendance(tg_id, session_id, status, updated_at)
                VALUES(?,?,?,datetime('now'))
                ON CONFLICT(tg_id, session_id) DO UPDATE SET
                  status=excluded.status,
                  updated_at=excluded.updated_at
                """,
                (tg_id, session_id, status),
            )
            await db.commit()

    # ------------------ Stats ------------------

    async def get_stats(self, tg_id: int) -> Dict[str, Any]:
        await self.ensure_stats_row(tg_id)
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cur = await db.execute("SELECT * FROM stats WHERE tg_id=?", (tg_id,))
            row = await cur.fetchone()
            await cur.close()
            return dict(row)

    async def inc_stat(self, tg_id: int, field: str, delta: int = 1) -> None:
        if field not in {"trainings", "goals", "assists"}:
            raise ValueError("Invalid stat field")
        await self.ensure_stats_row(tg_id)
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                f"UPDATE stats SET {field} = {field} + ?, updated_at=datetime('now') WHERE tg_id=?",
                (delta, tg_id),
            )
            await db.commit()

    # ------------------ Motivation ------------------

    async def get_random_motivation(self) -> str:
        async with aiosqlite.connect(self.db_path) as db:
            cur = await db.execute("SELECT text FROM motivation ORDER BY RANDOM() LIMIT 1")
            row = await cur.fetchone()
            await cur.close()
            return row[0] if row else "Keep going. One more step today."

    # ------------------ Admin / Users ------------------

    async def list_users(self, limit: int = 50) -> List[Dict[str, Any]]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cur = await db.execute(
                "SELECT tg_id, username, full_name, role FROM users ORDER BY created_at DESC LIMIT ?",
                (limit,),
            )
            rows = await cur.fetchall()
            await cur.close()
            return [dict(r) for r in rows]

    # ------------------ Settings ------------------

    async def get_settings(self, tg_id: int) -> Dict[str, Any]:
        await self.ensure_settings_row(tg_id)
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cur = await db.execute("SELECT * FROM user_settings WHERE tg_id=?", (tg_id,))
            row = await cur.fetchone()
            await cur.close()
            return dict(row)

    async def update_setting(self, tg_id: int, field: str, value: Any) -> None:
        if field not in {"position", "level", "language", "notifications"}:
            raise ValueError("Invalid settings field")
        await self.ensure_settings_row(tg_id)
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                f"UPDATE user_settings SET {field}=?, updated_at=datetime('now') WHERE tg_id=?",
                (value, tg_id),
            )
            await db.commit()

    # ------------------ Goals ------------------

    async def add_goal(self, tg_id: int, goal_text: str) -> int:
        async with aiosqlite.connect(self.db_path) as db:
            cur = await db.execute(
                "INSERT INTO goals(tg_id, goal_text, status, created_at) VALUES(?, ?, 'active', datetime('now'))",
                (tg_id, goal_text),
            )
            await db.commit()
            return cur.lastrowid

    async def get_active_goals(self, tg_id: int, limit: int = 5) -> List[Dict[str, Any]]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cur = await db.execute(
                "SELECT goal_id, goal_text, status, created_at FROM goals WHERE tg_id=? AND status='active' ORDER BY created_at DESC LIMIT ?",
                (tg_id, limit),
            )
            rows = await cur.fetchall()
            await cur.close()
            return [dict(r) for r in rows]

    async def mark_goal_done(self, tg_id: int, goal_id: int) -> None:
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "UPDATE goals SET status='done' WHERE tg_id=? AND goal_id=?",
                (tg_id, goal_id),
            )
            await db.commit()

