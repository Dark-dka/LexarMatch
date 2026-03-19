import logging
from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from bot.states.states import ProfileEdit
from bot.keyboards.reply import (
    main_menu_keyboard, profile_edit_keyboard,
    gender_keyboard, looking_for_keyboard, skip_keyboard
)
from bot.texts import (
    MY_PROFILE, MAIN_MENU, SKIP, BACK,
    ASK_NAME, ASK_AGE, ASK_CITY, ASK_BIO, ASK_PHOTO,
    AGE_INVALID, AGE_TOO_YOUNG, PHOTO_WRONG_TYPE,
    GENDER_MALE, GENDER_FEMALE,
)
from repositories.user_repo import get_user_by_telegram_id, update_user, add_photo

logger = logging.getLogger(__name__)
router = Router(name="profile")

GENDER_DISPLAY = {"male": "Парень 👦", "female": "Девушка 👧"}
LOOKING_DISPLAY = {"male": "Парней 👦", "female": "Девушек 👧", "any": "Всех 💙"}


def format_profile(user) -> str:
    bio = user.bio or "—"
    searching = "✅ Включён" if user.is_searching else "❌ Выключен"
    return MY_PROFILE.format(
        name=user.name or "—",
        age=user.age or "—",
        gender=GENDER_DISPLAY.get(user.gender, "—"),
        looking_for=LOOKING_DISPLAY.get(user.looking_for, "—"),
        city=user.city or "—",
        bio=bio,
        searching=searching,
    )


@router.message(F.text == "👤 Мой профиль")
async def my_profile(message: Message, state: FSMContext, session: AsyncSession):
    await state.clear()
    user = await get_user_by_telegram_id(session, message.from_user.id)
    if not user or not user.is_registered:
        await message.answer("❗ Сначала пройди регистрацию — нажми /start")
        return

    # Send photo + profile text
    main_photo = next((p for p in user.photos if p.is_main), None) or (user.photos[0] if user.photos else None)
    profile_text = format_profile(user)

    if main_photo:
        await message.answer_photo(
            photo=main_photo.file_id,
            caption=profile_text,
            parse_mode="HTML",
            reply_markup=profile_edit_keyboard(),
        )
    else:
        await message.answer(profile_text, parse_mode="HTML", reply_markup=profile_edit_keyboard())


# ─── Edit Handlers ─────────────────────────────────────────────────────────────

@router.message(F.text == "✏️ Имя")
async def edit_name_start(message: Message, state: FSMContext):
    await message.answer(ASK_NAME, parse_mode="HTML")
    await state.set_state(ProfileEdit.name)


@router.message(ProfileEdit.name, F.text)
async def edit_name_done(message: Message, state: FSMContext, session: AsyncSession):
    if message.text == BACK:
        await state.clear()
        await message.answer(MAIN_MENU, reply_markup=main_menu_keyboard(), parse_mode="HTML")
        return
    name = message.text.strip()
    if len(name) < 2 or len(name) > 32:
        await message.answer("❗ Имя должно быть от 2 до 32 символов.")
        return
    await update_user(session, message.from_user.id, name=name)
    await state.clear()
    await message.answer(f"✅ Имя изменено на <b>{name}</b>", parse_mode="HTML", reply_markup=main_menu_keyboard())


@router.message(F.text == "🎂 Возраст")
async def edit_age_start(message: Message, state: FSMContext):
    await message.answer(ASK_AGE, parse_mode="HTML")
    await state.set_state(ProfileEdit.age)


@router.message(ProfileEdit.age, F.text)
async def edit_age_done(message: Message, state: FSMContext, session: AsyncSession):
    if message.text == BACK:
        await state.clear()
        await message.answer(MAIN_MENU, reply_markup=main_menu_keyboard(), parse_mode="HTML")
        return
    try:
        age = int(message.text.strip())
    except ValueError:
        await message.answer(AGE_INVALID)
        return
    if age < 18 or age > 99:
        await message.answer(AGE_TOO_YOUNG if age < 18 else AGE_INVALID, parse_mode="HTML")
        return
    await update_user(session, message.from_user.id, age=age)
    await state.clear()
    await message.answer(f"✅ Возраст изменён на <b>{age}</b>", parse_mode="HTML", reply_markup=main_menu_keyboard())


@router.message(F.text == "🏙 Город")
async def edit_city_start(message: Message, state: FSMContext):
    await message.answer(ASK_CITY, parse_mode="HTML")
    await state.set_state(ProfileEdit.city)


@router.message(ProfileEdit.city, F.text)
async def edit_city_done(message: Message, state: FSMContext, session: AsyncSession):
    if message.text == BACK:
        await state.clear()
        await message.answer(MAIN_MENU, reply_markup=main_menu_keyboard(), parse_mode="HTML")
        return
    city = message.text.strip()
    await update_user(session, message.from_user.id, city=city)
    await state.clear()
    await message.answer(f"✅ Город изменён на <b>{city}</b>", parse_mode="HTML", reply_markup=main_menu_keyboard())


@router.message(F.text == "📝 О себе")
async def edit_bio_start(message: Message, state: FSMContext):
    await message.answer(ASK_BIO, reply_markup=skip_keyboard(), parse_mode="HTML")
    await state.set_state(ProfileEdit.bio)


@router.message(ProfileEdit.bio, F.text)
async def edit_bio_done(message: Message, state: FSMContext, session: AsyncSession):
    if message.text == BACK:
        await state.clear()
        await message.answer(MAIN_MENU, reply_markup=main_menu_keyboard(), parse_mode="HTML")
        return
    bio = None if message.text == SKIP else message.text.strip()[:500]
    await update_user(session, message.from_user.id, bio=bio)
    await state.clear()
    await message.answer("✅ Описание обновлено!", reply_markup=main_menu_keyboard())


@router.message(F.text == "📸 Фото")
async def edit_photo_start(message: Message, state: FSMContext):
    await message.answer(ASK_PHOTO, parse_mode="HTML")
    await state.set_state(ProfileEdit.photo)


@router.message(ProfileEdit.photo, F.photo)
async def edit_photo_done(message: Message, state: FSMContext, session: AsyncSession):
    user = await get_user_by_telegram_id(session, message.from_user.id)
    file_id = message.photo[-1].file_id
    await add_photo(session, user.id, file_id, is_main=True)
    await state.clear()
    await message.answer("✅ Фото обновлено!", reply_markup=main_menu_keyboard())


@router.message(ProfileEdit.photo, ~F.photo)
async def edit_photo_wrong(message: Message):
    await message.answer(PHOTO_WRONG_TYPE, parse_mode="HTML")


@router.message(F.text == "🔎 Поиск вкл/выкл")
async def toggle_search(message: Message, session: AsyncSession):
    user = await get_user_by_telegram_id(session, message.from_user.id)
    new_val = not user.is_searching
    await update_user(session, message.from_user.id, is_searching=new_val)
    status = "✅ включён" if new_val else "❌ выключен"
    await message.answer(f"🔎 Поиск {status}.", reply_markup=main_menu_keyboard())


@router.message(F.text == BACK)
async def go_back(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(MAIN_MENU, reply_markup=main_menu_keyboard(), parse_mode="HTML")
