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
            "Endi havolani yuboring."
        )

    elif text == "ℹ️ Yordam":
        await start(message)

    elif text.startswith("https://"):
        mode = user_modes.pop(user_id, "video")
        await handle_download(message, mode)

    else:
        await message.answer(
            "Havolani yuboring yoki menyudan Video/MP3 rejimini tanlang."
        )