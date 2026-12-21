"""Telegram userbot (Telethon): сохраняет исчезающие медиа и отслеживает удаления/правки."""
import asyncio
import os
import sqlite3
import time
from pathlib import Path

from dotenv import load_dotenv
from telethon import TelegramClient, events

load_dotenv()
API_ID = int(os.environ["API_ID"])
API_HASH = os.environ["API_HASH"]
SESSION = os.getenv("SESSION_NAME", "userbot")
LOG_CHAT = os.getenv("LOG_CHAT", "me")
MAX_CACHE = int(float(os.getenv("MAX_CACHE_MB", "20")) * 1024 * 1024)

MEDIA_DIR = Path("media")
MEDIA_DIR.mkdir(exist_ok=True)

db = sqlite3.connect("cache.db", check_same_thread=False)
db.execute(
    """CREATE TABLE IF NOT EXISTS msgs(
        chat_id INTEGER, msg_id INTEGER, sender TEXT, chat_title TEXT,
        text TEXT, file TEXT, kind TEXT, ts REAL,
        PRIMARY KEY(chat_id, msg_id))"""
)
db.commit()

client = TelegramClient(SESSION, API_ID, API_HASH)


def kind_of(m) -> str:
    if m.video_note:
        return "кружок"
    if m.voice:
        return "голосовое"
    if m.video:
        return "видео"
    if m.photo:
        return "фото"
    if m.media:
        return "файл"
    return "текст"


def is_ttl(m) -> bool:
    return bool(m.media and getattr(m.media, "ttl_seconds", None))


def who(user) -> str:
    if not user:
        return "?"
    name = " ".join(filter(None, [getattr(user, "first_name", None), getattr(user, "last_name", None)]))
    name = name or getattr(user, "title", None) or "?"
    uname = getattr(user, "username", None)
    return f"{name} (@{uname})" if uname else f"{name} [{user.id}]"


async def store(m, force_media=False):
    sender = await m.get_sender()
    chat = await m.get_chat()
    path = None
    size = getattr(m.file, "size", 0) or 0
    if m.media and m.file and (force_media or size <= MAX_CACHE):
        try:
            path = await m.download_media(file=str(MEDIA_DIR / f"{m.chat_id}_{m.id}"))
        except Exception as e:  # noqa: BLE001
            print("download failed:", e)
    db.execute(
        "INSERT OR REPLACE INTO msgs VALUES(?,?,?,?,?,?,?,?)",
        (m.chat_id, m.id, who(sender), getattr(chat, "title", None) or who(chat),
         m.raw_text or "", path, kind_of(m), time.time()),
    )
    db.commit()
    return path, sender, chat


@client.on(events.NewMessage(incoming=True))
async def on_new(ev):
    m = ev.message
    ttl = is_ttl(m)
    path, sender, chat = await store(m, force_media=ttl)
    if ttl and path:
        await client.send_file(
            LOG_CHAT, path,
            caption=f"🔥 Исчезающее ({kind_of(m)}) от {who(sender)}\nЧат: {getattr(chat, 'title', None) or who(chat)}\n{m.raw_text or ''}",
        )


@client.on(events.MessageEdited(incoming=True))
async def on_edit(ev):
    m = ev.message
    row = db.execute("SELECT text, sender FROM msgs WHERE chat_id=? AND msg_id=?", (m.chat_id, m.id)).fetchone()
    if row and row[0] != (m.raw_text or ""):
        await client.send_message(
            LOG_CHAT, f"✏️ Правка от {row[1]}\n\nБыло:\n{row[0]}\n\nСтало:\n{m.raw_text}"
        )
        db.execute("UPDATE msgs SET text=? WHERE chat_id=? AND msg_id=?", (m.raw_text or "", m.chat_id, m.id))
        db.commit()


@client.on(events.MessageDeleted())
async def on_delete(ev):
    for mid in ev.deleted_ids:
        # В личках и обычных группах chat_id в событии нет — ищем только по msg_id.
        if ev.chat_id:
            row = db.execute("SELECT * FROM msgs WHERE chat_id=? AND msg_id=?", (ev.chat_id, mid)).fetchone()
        else:
            row = db.execute("SELECT * FROM msgs WHERE msg_id=? ORDER BY ts DESC", (mid,)).fetchone()
        if not row:
            continue
        _, _, sender, title, text, path, kind, _ = row
        caption = f"🗑 Удалено ({kind}) от {sender}\nЧат: {title}\n\n{text}"
        if path and Path(path).exists():
            await client.send_file(LOG_CHAT, path, caption=caption[:1024])
        else:
            await client.send_message(LOG_CHAT, caption)


async def main():
    await client.start()
    print("Userbot запущен.")
    await client.run_until_disconnected()


if __name__ == "__main__":
    asyncio.run(main())
