import logging
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession

from bot.states.states import AdminState
from bot.keyboards.reply import main_menu_keyboard, admin_keyboard
from bot.texts import (
    ADMIN_MENU, ADMIN_NOT_ALLOWED, ADMIN_STATS, BACK, MAIN_MENU,
    BAN_SUCCESS, UNBAN_SUCCESS, USER_NOT_FOUND,
)
from repositories.user_repo import get_all_users, get_stats, update_user, get_user_by_id
from repositories.match_repo import get_match_count
from repositories.report_repo import get_all_reports, get_report_count
from config import settings

logger = logging.getLogger(__name__)
router = Router(name="admin")


def is_admin(telegram_id: int) -> bool:
    return telegram_id in settings.ADMIN_IDS


@router.message(Command("admin"))
async def cmd_admin(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        await message.answer(ADMIN_NOT_ALLOWED)
        return
    await state.clear()
    await message.answer(ADMIN_MENU, parse_mode="HTML", reply_markup=admin_keyboard())


@router.message(F.text == "📊 Статистика")
async def admin_stats(message: Message, session: AsyncSession):
    if not is_admin(message.from_user.id):
        return

    stats = await get_stats(session)
    matches = await get_match_count(session)
    await message.answer(
        ADMIN_STATS.format(
            total=stats["total"],
            active=stats["active"],
            banned=stats["banned"],
            matches=matches,
        ),
        parse_mode="HTML",
    )


@router.message(F.text == "📋 Последние жалобы")
async def admin_reports(message: Message, session: AsyncSession):
    if not is_admin(message.from_user.id):
        return

    reports = await get_all_reports(session, limit=20)
    if not reports:
        await message.answer("Жалоб пока нет.")
        return

    lines = ["📋 <b>Последние жалобы:</b>\n"]
    for r in reports:
        lines.append(f"От user_id={r.from_user_id} → на user_id={r.to_user_id} | <i>{r.reason}</i>")
    await message.answer("\n".join(lines), parse_mode="HTML")


@router.message(F.text == "🚫 Бан пользователя")
async def admin_ban_start(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    await message.answer("Введи Telegram ID пользователя для бана:")
    await state.set_state(AdminState.ban_user)


@router.message(AdminState.ban_user, F.text)
async def admin_ban_execute(message: Message, state: FSMContext, session: AsyncSession):
    await state.clear()
    try:
        tg_id = int(message.text.strip())
    except ValueError:
        await message.answer("❗ Некорректный ID.")
        return

    from repositories.user_repo import get_user_by_telegram_id
    user = await get_user_by_telegram_id(session, tg_id)
    if not user:
        await message.answer(USER_NOT_FOUND)
        return

    await update_user(session, tg_id, is_banned=True, is_searching=False)
    await message.answer(BAN_SUCCESS.format(tg_id=tg_id), parse_mode="HTML")


@router.message(F.text == "✅ Разбан пользователя")
async def admin_unban_start(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    await message.answer("Введи Telegram ID пользователя для разбана:")
    await state.set_state(AdminState.unban_user)


@router.message(AdminState.unban_user, F.text)
async def admin_unban_execute(message: Message, state: FSMContext, session: AsyncSession):
    await state.clear()
    try:
        tg_id = int(message.text.strip())
    except ValueError:
        await message.answer("❗ Некорректный ID.")
        return

    from repositories.user_repo import get_user_by_telegram_id
    user = await get_user_by_telegram_id(session, tg_id)
    if not user:
        await message.answer(USER_NOT_FOUND)
        return

    await update_user(session, tg_id, is_banned=False)
    await message.answer(UNBAN_SUCCESS.format(tg_id=tg_id), parse_mode="HTML")
