import logging
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession

from bot.states.states import ReportState
from bot.keyboards.reply import main_menu_keyboard, report_reason_keyboard
from bot.texts import (
    ASK_REPORT_REASON, REPORT_REASONS, REPORT_SENT, BACK, MAIN_MENU
)
from repositories.user_repo import get_user_by_telegram_id
from repositories.match_repo import get_active_match, get_partner_id, close_match
from repositories.report_repo import add_report, get_report_count, ban_user
from bot.services.moderation import check_and_ban
from config import settings

logger = logging.getLogger(__name__)
router = Router(name="report")


@router.callback_query(F.data.startswith("report:"))
async def report_from_discovery(callback: CallbackQuery, state: FSMContext):
    target_id = int(callback.data.split(":")[1])
    await state.update_data(target_user_id=target_id)
    await state.set_state(ReportState.reason)
    await callback.message.answer(
        ASK_REPORT_REASON,
        parse_mode="HTML",
        reply_markup=report_reason_keyboard(REPORT_REASONS),
    )
    await callback.answer()


@router.callback_query(F.data == "chat:report")
async def report_from_chat(callback: CallbackQuery, state: FSMContext, session: AsyncSession):
    user = await get_user_by_telegram_id(session, callback.from_user.id)
    if not user:
        await callback.answer()
        return

    match = await get_active_match(session, user.id)
    if not match:
        await callback.answer("У тебя нет активного чата.", show_alert=True)
        return

    partner_db_id = await get_partner_id(match, user.id)
    await state.update_data(target_user_id=partner_db_id)
    await state.set_state(ReportState.reason)
    await callback.message.answer(
        ASK_REPORT_REASON,
        parse_mode="HTML",
        reply_markup=report_reason_keyboard(REPORT_REASONS),
    )
    await callback.answer()


@router.message(ReportState.reason, F.text)
async def report_reason_received(message: Message, state: FSMContext, session: AsyncSession):
    if message.text == BACK:
        await state.clear()
        await message.answer(MAIN_MENU, reply_markup=main_menu_keyboard(), parse_mode="HTML")
        return

    reason = message.text if message.text in REPORT_REASONS else "Другое"
    data = await state.get_data()
    target_id = data.get("target_user_id")

    reporter = await get_user_by_telegram_id(session, message.from_user.id)
    if not reporter or not target_id:
        await state.clear()
        return

    await add_report(session, reporter.id, target_id, reason)
    await state.clear()
    await message.answer(REPORT_SENT, parse_mode="HTML", reply_markup=main_menu_keyboard())

    # Auto-ban check
    await check_and_ban(session, target_id, message.bot)


@router.message(Command("report"))
async def cmd_report(message: Message, state: FSMContext, session: AsyncSession):
    user = await get_user_by_telegram_id(session, message.from_user.id)
    if not user:
        return

    match = await get_active_match(session, user.id)
    if not match:
        await message.answer("У тебя нет активного чата для жалобы.")
        return

    partner_db_id = await get_partner_id(match, user.id)
    await state.update_data(target_user_id=partner_db_id)
    await state.set_state(ReportState.reason)
    await message.answer(ASK_REPORT_REASON, parse_mode="HTML", reply_markup=report_reason_keyboard(REPORT_REASONS))
