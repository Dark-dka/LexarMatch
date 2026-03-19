import logging
from aiogram import Router, F, Bot
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession

from bot.keyboards.reply import main_menu_keyboard
from bot.keyboards.inline import confirm_stop_keyboard
from bot.texts import (
    NO_ACTIVE_CHAT, CHAT_STOPPED_YOU, CHAT_STOPPED_PARTNER,
    CONTACT_BLOCKED, MAIN_MENU,
)
from repositories.user_repo import get_user_by_telegram_id, get_user_by_id
from repositories.match_repo import get_active_match, close_match, get_partner_id
from bot.services.chat_proxy import proxy_message

logger = logging.getLogger(__name__)
router = Router(name="chat")

BLOCKED_CONTENT_TYPES = {"contact", "location", "venue"}


@router.message(Command("stop"))
async def cmd_stop(message: Message, session: AsyncSession, bot: Bot):
    user = await get_user_by_telegram_id(session, message.from_user.id)
    if not user:
        return

    match = await get_active_match(session, user.id)
    if not match:
        await message.answer(NO_ACTIVE_CHAT, parse_mode="HTML")
        return

    await message.answer("Хочешь завершить чат?", reply_markup=confirm_stop_keyboard())


@router.callback_query(F.data.startswith("confirm_stop:"))
async def confirm_stop(callback: CallbackQuery, session: AsyncSession, bot: Bot):
    action = callback.data.split(":")[1]
    if action == "no":
        await callback.answer("Хорошо, продолжайте общаться! 💬")
        await callback.message.delete()
        return

    user = await get_user_by_telegram_id(session, callback.from_user.id)
    if not user:
        await callback.answer()
        return

    match = await get_active_match(session, user.id)
    if not match:
        await callback.answer(NO_ACTIVE_CHAT, show_alert=True)
        return

    partner_id = await get_partner_id(match, user.id)
    partner = await get_user_by_id(session, partner_id)

    await close_match(session, match.id)

    await callback.message.edit_text(CHAT_STOPPED_YOU, parse_mode="HTML")
    await callback.message.answer(MAIN_MENU, reply_markup=main_menu_keyboard(), parse_mode="HTML")

    if partner:
        try:
            await bot.send_message(
                partner.telegram_id, CHAT_STOPPED_PARTNER,
                parse_mode="HTML", reply_markup=main_menu_keyboard()
            )
        except Exception as e:
            logger.warning(f"Could not notify partner {partner.telegram_id}: {e}")

    await callback.answer()


@router.message(Command("stop"))
async def ignore_stop_no_chat(message: Message):
    await message.answer(NO_ACTIVE_CHAT)


# ─── Chat message proxy ────────────────────────────────────────────────────────

@router.message(F.text | F.photo | F.voice | F.sticker | F.video_note | F.audio)
async def chat_message_proxy(message: Message, session: AsyncSession, bot: Bot, state: FSMContext):
    # Only proxy if user has an active match and is not in any FSM state
    current_state = await state.get_state()
    if current_state is not None:
        return  # Let FSM handlers deal with it

    user = await get_user_by_telegram_id(session, message.from_user.id)
    if not user or not user.is_registered:
        return

    match = await get_active_match(session, user.id)
    if not match:
        return  # No active chat, ignore

    # Block contact/username sharing
    if message.contact or message.location:
        await message.answer(CONTACT_BLOCKED, parse_mode="HTML")
        return

    # Block text messages containing @username patterns
    if message.text and "@" in message.text:
        await message.answer(CONTACT_BLOCKED, parse_mode="HTML")
        return

    partner_id_db = await get_partner_id(match, user.id)
    partner = await get_user_by_id(session, partner_id_db)
    if not partner:
        return

    await proxy_message(bot, message, partner.telegram_id, session, match.id, user.id)
