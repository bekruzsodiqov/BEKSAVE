
import asyncio
import logging
import os
import re
import tempfile
from pathlib import Path
from urllib.parse import urlparse

from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import Message, FSInputFile, ReplyKeyboardMarkup, KeyboardButton
from aiogram.enums import ChatAction
from yt_dlp import YoutubeDL

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
MAX_FILE_MB = int(os.getenv("MAX_FILE_MB", "48"))
MAX_DURATION = int(os.getenv("MAX_DURATION_SECONDS", "1800"))

ALLOWED_HOSTS = {
    "youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be",
    "instagram.com", "www.instagram.com",
    "tiktok.com", "www.tiktok.com", "vm.tiktok.com", "vt.tiktok.com",
}

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("beksave")

MENU = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="🎬 Video yuklash"), KeyboardButton(text="🎵 MP3 yuklash")],
        [KeyboardButton(text="ℹ️ Yordam")]
    ],
    resize_keyboard=True
)

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN .env faylida ko'rsatilmagan")

bot = Bot(BOT_TOKEN)
dp = Dispatcher()


def valid_media_url(raw: str) -> bool:
    try:
        parsed = urlparse(raw.strip())
        host = (parsed.hostname or "").lower()
        return parsed.scheme == "https" and any(
            host == domain or host.endswith("." + domain)
            for domain in ALLOWED_HOSTS
        )
    except Exception:
        return False


def download_media(url: str, mode: str, folder: str) -> tuple[Path, dict]:
    outtmpl = str(Path(folder) / "%(id)s.%(ext)s")

    opts = {
        "outtmpl": outtmpl,
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "socket_timeout": 25,
        "retries": 2,
        "fragment_retries": 2,
        "max_filesize": MAX_FILE_MB * 1024 * 1024,
        "match_filter": lambda info, *, incomplete: (
            "Video 30 daqiqadan uzun"
            if info.get("duration") and info["duration"] > MAX_DURATION
            else None
        ),
    }

    if mode == "audio":
        opts.update({
            "format": "bestaudio/best",
            "postprocessors": [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }],
        })
    else:
        opts.update({
            "format": "bv*+ba/b",
            "merge_output_format": "mp4",
        })

    with YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=True)
        path = Path(ydl.prepare_filename(info))

        if mode == "audio":
            path = path.with_suffix(".mp3")

        if not path.exists():
            candidates = list(Path(folder).glob(f"{info.get('id', '*')}.*"))
            if candidates:
                path = candidates[0]

        if not path.exists():
            candidates = [p for p in Path(folder).iterdir() if p.is_file()]
            if candidates:
                path = candidates[0]

        if not path.exists():
            raise FileNotFoundError("Yuklangan fayl topilmadi")

        return path, info


@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "🎬 <b>BEKSAVE</b>\n\n"
        "YouTube, Instagram yoki TikTok havolasini yuboring.\n"
        "Video uchun /video, MP3 musiqa uchun /audio buyrug'idan foydalaning.\n\n"
        "Faqat yuklab olishga ruxsatingiz bor kontentdan foydalaning.",
        parse_mode="HTML",
        reply_markup=MENU
    )


@dp.message(F.text.startswith("/video"))
async def video_command(message: Message):
    await handle_download(message, "video")


@dp.message(F.text.startswith("/audio"))
async def audio_command(message: Message):
    await handle_download(message, "audio")


@dp.message(F.text)
async def default_text(message: Message):
    text = message.text.strip()

    if text == "🎬 Video yuklash":
        await message.answer(
            "Video havolasini /video dan keyin yuboring.\n"
            "Masalan: /video https://..."
        )
    elif text == "🎵 MP3 yuklash":
        await message.answer(
            "Musiqa havolasini /audio dan keyin yuboring.\n"
            "Masalan: /audio https://..."
        )
    elif text == "ℹ️ Yordam":
        await start(message)
    elif text.startswith("https://"):
        await handle_download(message, "video")
    else:
        await message.answer(
            "Havolani yuboring yoki /video va /audio buyruqlaridan foydalaning."
        )


async def handle_download(message: Message, mode: str):
    parts = (message.text or "").split()
    url = next((p for p in parts[1:] if p.startswith("http")), None)

    if url is None and len(parts) == 1 and parts[0].startswith("https://"):
        url = parts[0]

    if not url or not valid_media_url(url):
        await message.answer(
            "❗ YouTube, Instagram yoki TikTok havolasini to'g'ri yuboring."
        )
        return

    status = await message.answer("⏳ Yuklanmoqda... Biroz kuting.")
    await bot.send_chat_action(message.chat.id, ChatAction.UPLOAD_DOCUMENT)

    try:
        with tempfile.TemporaryDirectory(prefix="media_") as tmp:
            path, info = await asyncio.to_thread(download_media, url, mode, tmp)

            size_mb = path.stat().st_size / (1024 * 1024)

            if size_mb > MAX_FILE_MB:
                await status.edit_text(
                    f"Fayl {size_mb:.1f} MB. Telegram bot limiti uchun "
                    f"{MAX_FILE_MB} MB dan kichik fayl kerak."
                )
                return

            caption = (info.get("title") or "Media")[:900]
            upload = FSInputFile(path)

            if mode == "audio":
                await message.answer_audio(upload, caption=caption)
            else:
                await message.answer_video(
                    upload,
                    caption=caption,
                    supports_streaming=True
                )

            await status.delete()

    except Exception as exc:
        log.exception("Download failed")
        reason = str(exc).replace("<", "").replace(">", "")[:300]

        await status.edit_text(
            "❌ Yuklab bo'lmadi. Havola ochiq ekanini tekshiring "
            "yoki boshqa havola yuboring.\n"
            f"<code>{reason}</code>",
            parse_mode="HTML"
        )


async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
