import asyncio
import os
import requests
from telethon import TelegramClient, events
from telethon.sessions import StringSession
from telethon.tl.types import MessageMediaPhoto

# ─── Config from environment variables ───────────────────────────────────────
API_ID         = int(os.environ["API_ID"])
API_HASH       = os.environ["API_HASH"]
SESSION_STRING = os.environ["SESSION_STRING"]
TG_CHANNEL     = os.environ["TG_CHANNEL"]
DISCORD_WEBHOOK= os.environ["DISCORD_WEBHOOK"]
FORWARD_TEXT   = os.environ.get("FORWARD_TEXT", "true").lower() == "true"
FORWARD_MEDIA  = os.environ.get("FORWARD_MEDIA", "true").lower() == "true"

# ─── Stats ────────────────────────────────────────────────────────────────────
stats = {"forwarded": 0, "errors": 0, "skipped": 0}

def log(msg, level="INFO"):
    icons = {"INFO": "ℹ", "OK": "✅", "ERR": "❌", "WARN": "⚠️"}
    print(f"[{level}] {icons.get(level,'•')} {msg}", flush=True)

# ─── Discord sender ───────────────────────────────────────────────────────────
async def send_to_discord(client, msg):
    text = msg.text or ""

    if isinstance(msg.media, MessageMediaPhoto) and FORWARD_MEDIA:
        path = await msg.download_media(file="/tmp/temp_media")
        if path:
            with open(path, "rb") as f:
                files = {"file": (os.path.basename(path), f, "image/jpeg")}
                data = {"content": text[:2000]} if text else {}
                resp = requests.post(DISCORD_WEBHOOK, data=data, files=files, timeout=15)
            os.remove(path)
            resp.raise_for_status()
            return

    if text and FORWARD_TEXT:
        resp = requests.post(DISCORD_WEBHOOK, json={"content": text[:2000]}, timeout=15)
        resp.raise_for_status()
    elif msg.media and FORWARD_MEDIA:
        resp = requests.post(DISCORD_WEBHOOK, json={"content": "📎 *[Медіафайл із Telegram]*"}, timeout=15)
        resp.raise_for_status()

# ─── Main ─────────────────────────────────────────────────────────────────────
async def main():
    log(f"Запуск бота...")
    log(f"Канал: {TG_CHANNEL}")
    log(f"Текст: {FORWARD_TEXT} | Медіа: {FORWARD_MEDIA}")

    client = TelegramClient(StringSession(SESSION_STRING), API_ID, API_HASH)
    await client.start()
    log("Підключено до Telegram!", "OK")

    @client.on(events.NewMessage(chats=TG_CHANNEL))
    async def handler(event):
        msg = event.message
        text = msg.text or ""
        has_media = msg.media is not None

        if not text and not has_media:
            stats["skipped"] += 1
            return

        if has_media and not FORWARD_MEDIA and not text:
            stats["skipped"] += 1
            return

        try:
            await send_to_discord(client, msg)
            stats["forwarded"] += 1
            preview = (text[:60] + "...") if len(text) > 60 else text or "[медіа]"
            log(f"Переслано: {preview}", "OK")
        except Exception as e:
            stats["errors"] += 1
            log(f"Помилка: {e}", "ERR")

        log(f"Статистика — Переслано: {stats['forwarded']} | Помилок: {stats['errors']}", "INFO")

    log("Слухаю новини... 👂")
    await client.run_until_disconnected()

if __name__ == "__main__":
    asyncio.run(main())
