# BEKSAVE — Telegram Media Bot

YouTube, Instagram va TikTok havolalarini qabul qiladigan Telegram bot. Video yoki MP3 rejimi mavjud. Bot faqat ochiq va foydalanuvchi yuklab olishga huquqi bor kontent uchun mo'ljallangan; DRM, login/paywall yoki boshqa kirish cheklovlarini chetlab o'tmaydi.

## 1. Bot tokenini olish
1. Telegram'da `@BotFather` ni oching va `/newbot` yuboring. Bot nomini `BEKSAVE` qiling, username sifatida `beksave_bot` ni kiriting (agar band bo'lsa, boshqa username tanlang).
2. `/newbot` yuboring va bot nomi/username tanlang.
3. Berilgan tokenni nusxalang.
4. `.env.example` faylidan `.env` nusxa yarating va `BOT_TOKEN=` qatoriga tokenni kiriting. Tokenni hech kimga yubormang va GitHub'ga joylamang.

## 2. VPS'da 24/7 ishga tushirish (Docker)
Ubuntu 22.04/24.04 VPS tavsiya etiladi.
```bash
sudo apt update
sudo apt install -y docker.io docker-compose-v2
sudo systemctl enable --now docker
```
Loyiha papkasiga o'ting, `.env` yarating, so'ng:
```bash
cp .env.example .env
nano .env
sudo docker compose up -d --build
sudo docker compose logs -f
```
Server qayta ishga tushsa ham `restart: unless-stopped` sabab bot avtomatik ishga tushadi.

## 3. Buyruqlar
- `/start` — yordam
- `/video https://...` — video yuklash
- `/audio https://...` — MP3 yuklash
- Faqat havola yuborilsa — video rejimi

## Muhim cheklovlar
- Telegram Bot API orqali bot yuboradigan fayl hajmi amalda 50 MB atrofida cheklangan; loyiha 48 MB chegarasini ishlatadi.
- Juda katta fayllar, ayrim Instagram postlari va platforma cheklovlari sabab yuklanmasligi mumkin.
- Faqat o'zingiz yaratgan, ruxsat olingan yoki platforma shartlari bo'yicha yuklab olish mumkin bo'lgan kontentni saqlang.
- YouTube/Instagram/TikTok qoidalari va mualliflik huquqiga rioya qiling. Bot DRM yoki login talab qiladigan yopiq kontentni aylanib o'tish uchun mo'ljallanmagan.
- `yt-dlp` tez-tez yangilanadi. Muammo bo'lsa `sudo docker compose build --no-cache && sudo docker compose up -d` bilan yangilang.

## Xavfsizlik
`.env` faylidagi token maxfiy. Token oshkor bo'lsa, BotFather orqali yangilang. VPS'da SSH kalitlaridan foydalaning va operatsion tizimni muntazam yangilang.
