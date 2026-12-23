
import asyncio
import logging
import os
import tempfile
from pathlib import Path
from urllib.parse import urlparse

from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import (
    Message,
    FSInputFile,
    ReplyKeyboardMarkup,
    KeyboardButton,
)
from aiogram.enums import ChatAction
from yt_dlp import YoutubeDL

load_dotenv()

BOT_TOKEN = (
    os.getenv("BOT_TOKEN")
    or os.getenv("TELEGRAM_BOT_TOKEN")
    or os.getenv("TOKEN")
)

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN .env yoki hosting environment'da topilmadi!")

logging.basicConfig(level=logging.INFO)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

user_modes = {}

ALLOWED_HOSTS = {
    "youtube.com",
    "www.youtube.com",
    "m.youtube.com",
    "youtu.be",
    "instagram.com",
    "www.instagram.com",
    "tiktok.com",
    "www.tiktok.com",
    "vm.tiktok.com",
    "facebook.com",
    "www.facebook.com",
    "fb.watch",
    "pinterest.com",
    "www.pinterest.com",
    "pin.it",
    "x.com",
    "www.x.com",
    "twitter.com",
    "www.twitter.com",
    "threads.net",
    "www.threads.net",
    "vk.com",
    "www.vk.com",
    "likee.video",
    "www.likee.video",
}

MENU = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text="🎬 Video yuklash"),
            KeyboardButton(text="🎵 MP3 yuklash"),
        ],
        [
            KeyboardButton(text="🎶 Musiqa qidirish"),
            KeyboardButton(text="🎧 Shazam"),
        ],
        [
            KeyboardButton(text="ℹ️ Yordam"),
        ],
    ],
    resize_keyboard=True,
    input_field_placeholder="Kerakli xizmatni tanlang...",
)


def valid_media_url(url: str) -> bool:
    try:
        parsed = urlparse(url.strip())

        if parsed.scheme not in ("http", "https"):
            return False

        if not parsed.hostname:
            return False

        host = parsed.hostname.lower()

        return any(
            host == allowed or host.endswith("." + allowed)
            for allowed in ALLOWED_HOSTS
        )
    except Exception:
        return False


def download_media(url: str, mode: str, folder: str) -> Path:
    output_template = str(Path(folder) / "%(id)s.%(ext)s")

    options = {
        "outtmpl": output_template,
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "restrictfilenames": True,
        "socket_timeout": 30,
        "retries": 2,
    }

    if mode == "audio":
        options.update({
            "format": "bestaudio/best",
            "postprocessors": [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }],
        })
    else:
        options.update({
            "format": (
                "bestvideo[height<=1080]+bestaudio/"
                "best[height<=1080]/best"
            ),
            "merge_output_format": "mp4",
        })

    with YoutubeDL(options) as ydl:
        ydl.extract_info(url, download=True)

    folder_path = Path(folder)

    if mode == "audio":
        extensions = {".mp3"}
    else:
        extensions = {".mp4", ".mkv", ".webm", ".mov"}

    candidates = [
        p for p in folder_path.iterdir()
        if p.is_file() and p.suffix.lower() in extensions
    ]

    if not candidates:
        raise FileNotFoundError("Yuklangan fayl topilmadi.")

    return max(candidates, key=lambda p: p.stat().st_mtime)


async def send_download(message: Message, url: str, mode: str):
    if not valid_media_url(url):
        await message.answer(
            "❌ Havola noto‘g‘ri yoki bu platforma qo‘llab-quvvatlanmaydi."
        )
        return

    status = await message.answer("⏳ Yuklanmoqda, biroz kuting...")

    with tempfile.TemporaryDirectory() as folder:
        try:
            await bot.send_chat_action(
                chat_id=message.chat.id,
                action=ChatAction.UPLOAD_DOCUMENT,
            )

            file_path = await asyncio.to_thread(
                download_media, url, mode, folder
            )

            file_size = file_path.stat().st_size

            if file_size > 49 * 1024 * 1024:
                await status.edit_text(
                    "❌ Fayl juda katta. Telegram orqali yuborish "
                    "uchun 49 MB dan kichik fayl kerak."
                )
                return

            input_file = FSInputFile(file_path)

            if mode == "audio":
                await message.answer_audio(
                    audio=input_file,
                    caption="🎵 BEKSAVE orqali yuklandi",
                )
            else:
                if file_path.suffix.lower() == ".mp4":
                    await message.answer_video(
                        video=input_file,
                        caption="🎬 BEKSAVE orqali yuklandi",
                    )
                else:
                    await message.answer_document(
                        document=input_file,
                        caption="🎬 BEKSAVE orqali yuklandi",
                    )

            await status.delete()

        except Exception as error:
            logging.exception("Yuklashda xatolik")
            await status.edit_text(
                "❌ Yuklash amalga oshmadi.\n"
                "Havolani tekshiring yoki keyinroq urinib ko‘ring."
            )


@dp.message(CommandStart())
async def start_handler(message: Message):
    user_modes.pop(message.from_user.id, None)

    await message.answer(
        "🍌 <b>BEKSAVE PRO</b> ga xush kelibsiz!\n\n"
        "🎬 Video yuklash\n"
        "🎵 MP3 yuklash\n"
        "🎶 Musiqa qidirish\n"
        "🎧 Shazam\n\n"
        "Kerakli xizmatni menyudan tanlang.",
        reply_markup=MENU,
        parse_mode="HTML",
    )


@dp.message(Command("myid"))
async def get_my_id(message: Message):
    await message.answer(
        f"🆔 Sizning Telegram ID: <code>{message.from_user.id}</code>",
        parse_mode="HTML",
    )


@dp.message(Command("video"))
async def video_command(message: Message):
    parts = (message.text or "").split(maxsplit=1)

    if len(parts) < 2:
        user_modes[message.from_user.id] = "video"
        await message.answer("🎬 Endi video havolasini yuboring.")
        return

    await send_download(message, parts[1].strip(), "video")


@dp.message(Command("audio"))
async def audio_command(message: Message):
    parts = (message.text or "").split(maxsplit=1)

    if len(parts) < 2:
        user_modes[message.from_user.id] = "audio"
        await message.answer("🎵 Endi musiqa yoki video havolasini yuboring.")
        return

    await send_download(message, parts[1].strip(), "audio")


@dp.message(F.text)
async def default_text(message: Message):
    text = message.text.strip()
    user_id = message.from_user.id

    if text == "🎬 Video yuklash":
        user_modes[user_id] = "video"
        await message.answer(
            "🎬 Video rejimi tanlandi!\n"
            "Endi video havolasini yuboring."
        )

    elif text == "🎵 MP3 yuklash":
        user_modes[user_id] = "audio"
        await message.answer(
            "🎵 MP3 rejimi tanlandi!\n"
            "Endi musiqa yoki video havolasini yuboring."
        )

    elif text == "🎶 Musiqa qidirish":
        await message.answer(
            "🎶 Musiqa qidirish funksiyasi keyingi yangilanishda ulanadi."
        )

    elif text == "🎧 Shazam":
        await message.answer(
            "🎧 Shazam funksiyasi keyingi yangilanishda ulanadi.\n"
            "Hozircha musiqa aniqlash xizmati faol emas."
        )

    elif text == "ℹ️ Yordam":
        await message.answer(
            "ℹ️ BEKSAVE yordam\n\n"
            "🎬 Video yuklash — menyudan tanlang va havolani yuboring.\n"
            "🎵 MP3 yuklash — menyudan tanlang va havolani yuboring.\n\n"
            "Buyruqlar:\n"
            "/start — bosh menyu\n"
            "/video — video yuklash\n"
            "/audio — MP3 yuklash\n"
            "/myid — Telegram ID"
        )

    elif text.startswith("http://") or text.startswith("https://"):
        mode = user_modes.get(user_id)

        if not mode:
            await message.answer(
                "Avval menyudan 🎬 Video yoki 🎵 MP3 yuklashni tanlang."
            )
            return

        await send_download(message, text, mode)

    else:
        await message.answer(
            "Menyudan kerakli xizmatni tanlang yoki media havolasini yuboring.",
            reply_markup=MENU,
        )


async def main():
    logging.info("BEKSAVE PRO bot ishga tushdi")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
