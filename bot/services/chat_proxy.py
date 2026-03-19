import logging
from aiogram import Bot
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession
from models.message import Message as DBMessage

logger = logging.getLogger(__name__)

BLOCKED_KEYWORDS = ["@", "t.me/", "telegram.me/", "whatsapp", "instagram", "vk.com"]


def contains_blocked_content(text: str) -> bool:
    low = text.lower()
    return any(kw in low for kw in BLOCKED_KEYWORDS)


async def proxy_message(
    bot: Bot,
    message: Message,
    partner_telegram_id: int,
    session: AsyncSession,
    match_id: int,
    sender_db_id: int,
) -> None:
    """
    Forward a message from sender to partner via bot.
    Supports: text, photo, voice, sticker, video_note, audio.
    Blocks: contacts, locations, @usernames.
    """
    try:
        msg_type = "text"

        if message.text:
            if contains_blocked_content(message.text):
                from bot.texts import CONTACT_BLOCKED
                await message.answer(CONTACT_BLOCKED, parse_mode="HTML")
                return
            await bot.send_message(partner_telegram_id, f"💬 {message.text}")
            content = message.text

        elif message.photo:
            msg_type = "photo"
            caption = message.caption or ""
            if caption and contains_blocked_content(caption):
                from bot.texts import CONTACT_BLOCKED
                await message.answer(CONTACT_BLOCKED, parse_mode="HTML")
                return
            await bot.send_photo(partner_telegram_id, message.photo[-1].file_id, caption=caption)
            content = message.photo[-1].file_id

        elif message.voice:
            msg_type = "voice"
            await bot.send_voice(partner_telegram_id, message.voice.file_id)
            content = message.voice.file_id

        elif message.sticker:
            msg_type = "sticker"
            await bot.send_sticker(partner_telegram_id, message.sticker.file_id)
            content = message.sticker.file_id

        elif message.video_note:
            msg_type = "video_note"
            await bot.send_video_note(partner_telegram_id, message.video_note.file_id)
            content = message.video_note.file_id

        elif message.audio:
            msg_type = "audio"
            await bot.send_audio(partner_telegram_id, message.audio.file_id)
            content = message.audio.file_id

        else:
            return

        # Save message to DB
        db_msg = DBMessage(match_id=match_id, sender_id=sender_db_id, content=content, msg_type=msg_type)
        session.add(db_msg)
        await session.flush()

    except Exception as e:
        logger.error(f"Proxy error to {partner_telegram_id}: {e}")
