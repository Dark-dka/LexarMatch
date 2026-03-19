import logging
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession

from bot.keyboards.inline import discovery_keyboard
from bot.keyboards.reply import main_menu_keyboard
from bot.texts import (
    NO_PROFILES, LIKE_SENT, DISLIKE_SENT,
    DAILY_LIMIT_REACHED, ALREADY_LIKED, PROFILE_CARD, PROFILE_CARD_NO_BIO,
    BANNED_MESSAGE, MAIN_MENU,
)
from repositories.user_repo import get_user_by_telegram_id, get_next_profile, get_seen_user_ids, get_user_by_id
from repositories.like_repo import add_like, check_mutual_like, has_liked, get_daily_like_count
from repositories.match_repo import create_match
from bot.services.matching import notify_match
from config import settings

logger = logging.getLogger(__name__)
router = Router(name="discovery")


def build_profile_text(user) -> str:
    if user.bio:
        return PROFILE_CARD.format(
            name=user.name, age=user.age, city=user.city, bio=user.bio
        )
    return PROFILE_CARD_NO_BIO.format(name=user.name, age=user.age, city=user.city)


@router.message(F.text == "🔍 Смотреть анкеты")
async def browse_profiles(message: Message, state: FSMContext, session: AsyncSession):
    await state.clear()
    viewer = await get_user_by_telegram_id(session, message.from_user.id)

    if not viewer or not viewer.is_registered:
        await message.answer("❗ Сначала пройди регистрацию — нажми /start")
        return

    if viewer.is_banned:
        await message.answer(BANNED_MESSAGE)
        return

    if not viewer.is_searching:
        await message.answer("❌ Твой поиск выключен. Включи его в профиле.")
        return

    await show_next_profile(message, session, viewer)


async def show_next_profile(message: Message, session: AsyncSession, viewer):
    seen_ids = await get_seen_user_ids(session, viewer.id)
    profile = await get_next_profile(session, viewer, seen_ids)

    if not profile:
        await message.answer(NO_PROFILES, parse_mode="HTML")
        return

    main_photo = next((p for p in profile.photos if p.is_main), None) or (
        profile.photos[0] if profile.photos else None
    )
    caption = build_profile_text(profile)
    keyboard = discovery_keyboard(profile.id)

    if main_photo:
        await message.answer_photo(photo=main_photo.file_id, caption=caption, parse_mode="HTML", reply_markup=keyboard)
    else:
        await message.answer(caption, parse_mode="HTML", reply_markup=keyboard)


# ─── Like callback ─────────────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("like:"))
async def handle_like(callback: CallbackQuery, session: AsyncSession):
    target_db_id = int(callback.data.split(":")[1])
    viewer = await get_user_by_telegram_id(session, callback.from_user.id)

    if not viewer:
        await callback.answer("Сначала зарегистрируйся!", show_alert=True)
        return

    # Daily limit check
    if not viewer.is_vip:
        daily_count = await get_daily_like_count(session, viewer.id)
        if daily_count >= settings.DAILY_LIKE_LIMIT:
            await callback.answer(
                DAILY_LIMIT_REACHED.format(limit=settings.DAILY_LIKE_LIMIT),
                show_alert=True,
            )
            return

    # Already liked check
    if await has_liked(session, viewer.id, target_db_id):
        await callback.answer(ALREADY_LIKED, show_alert=True)
        return

    await add_like(session, viewer.id, target_db_id)
    await callback.answer(LIKE_SENT)

    # Check for mutual match
    is_mutual = await check_mutual_like(session, viewer.id, target_db_id)
    if is_mutual:
        match = await create_match(session, viewer.id, target_db_id)
        target = await get_user_by_id(session, target_db_id)
        await notify_match(callback.bot, match, viewer, target)

    # Show next profile automatically
    seen_ids = await get_seen_user_ids(session, viewer.id)
    from repositories.user_repo import get_next_profile
    next_profile = await get_next_profile(session, viewer, seen_ids)

    if next_profile:
        main_photo = next((p for p in next_profile.photos if p.is_main), None) or (
            next_profile.photos[0] if next_profile.photos else None
        )
        caption = build_profile_text(next_profile)
        keyboard = discovery_keyboard(next_profile.id)
        if main_photo:
            await callback.message.answer_photo(photo=main_photo.file_id, caption=caption, parse_mode="HTML", reply_markup=keyboard)
        else:
            await callback.message.answer(caption, parse_mode="HTML", reply_markup=keyboard)
    else:
        await callback.message.answer(NO_PROFILES, parse_mode="HTML")


# ─── Dislike callback ──────────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("dislike:"))
async def handle_dislike(callback: CallbackQuery, session: AsyncSession):
    target_db_id = int(callback.data.split(":")[1])
    viewer = await get_user_by_telegram_id(session, callback.from_user.id)

    if not viewer:
        await callback.answer()
        return

    # Record a "dislike" as a view-only like to prevent re-showing (we track seen via likes table)
    # Instead, we store in a separate seen key list via state or a lightweight approach:
    # For MVP we just add a dislike flag if user doesnt already have a like to the target
    if not await has_liked(session, viewer.id, target_db_id):
        # We silently add a "negative" like with a convention — we simply store the like
        # as a marker that this profile was seen. The same likes table works.
        await add_like(session, viewer.id, target_db_id)

    await callback.answer(DISLIKE_SENT)

    seen_ids = await get_seen_user_ids(session, viewer.id)
    next_profile = await get_next_profile(session, viewer, seen_ids)

    if next_profile:
        main_photo = next((p for p in next_profile.photos if p.is_main), None) or (
            next_profile.photos[0] if next_profile.photos else None
        )
        caption = build_profile_text(next_profile)
        keyboard = discovery_keyboard(next_profile.id)
        if main_photo:
            await callback.message.answer_photo(photo=main_photo.file_id, caption=caption, parse_mode="HTML", reply_markup=keyboard)
        else:
            await callback.message.answer(caption, parse_mode="HTML", reply_markup=keyboard)
    else:
        await callback.message.answer(NO_PROFILES, parse_mode="HTML")
