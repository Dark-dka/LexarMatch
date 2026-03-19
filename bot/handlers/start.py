import logging
from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from bot.states.states import Registration
from bot.keyboards.reply import (
    gender_keyboard, looking_for_keyboard, skip_keyboard, main_menu_keyboard
)
from bot.texts import (
    WELCOME, ASK_NAME, ASK_AGE, AGE_TOO_YOUNG, AGE_INVALID,
    ASK_GENDER, ASK_LOOKING_FOR, ASK_CITY, ASK_PHOTO, PHOTO_WRONG_TYPE,
    ASK_BIO, REGISTRATION_DONE, MAIN_MENU, SKIP, GENDER_MALE, GENDER_FEMALE,
    LOOKING_FOR_MALE, LOOKING_FOR_FEMALE, LOOKING_FOR_ANY,
    BANNED_MESSAGE,
)
from repositories.user_repo import get_or_create_user, update_user, add_photo

logger = logging.getLogger(__name__)
router = Router(name="start")


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext, session: AsyncSession):
    user, created = await get_or_create_user(
        session, message.from_user.id, message.from_user.username
    )

    if user.is_banned:
        await message.answer(BANNED_MESSAGE)
        return

    if user.is_registered:
        await state.clear()
        await message.answer(MAIN_MENU, reply_markup=main_menu_keyboard(), parse_mode="HTML")
        return

    await state.clear()
    await message.answer(WELCOME, parse_mode="HTML")
    await message.answer(ASK_NAME, parse_mode="HTML")
    await state.set_state(Registration.name)


# ─── Step 1: Name ──────────────────────────────────────────────────────────────

@router.message(Registration.name, F.text)
async def reg_name(message: Message, state: FSMContext):
    name = message.text.strip()
    if len(name) < 2 or len(name) > 32:
        await message.answer("❗ Имя должно быть от 2 до 32 символов. Попробуй снова.")
        return
    await state.update_data(name=name)
    await message.answer(ASK_AGE, parse_mode="HTML")
    await state.set_state(Registration.age)


# ─── Step 2: Age ───────────────────────────────────────────────────────────────

@router.message(Registration.age, F.text)
async def reg_age(message: Message, state: FSMContext):
    try:
        age = int(message.text.strip())
    except ValueError:
        await message.answer(AGE_INVALID)
        return

    if age < 18:
        await message.answer(AGE_TOO_YOUNG, parse_mode="HTML")
        return
    if age > 99:
        await message.answer(AGE_INVALID)
        return

    await state.update_data(age=age)
    await message.answer(ASK_GENDER, reply_markup=gender_keyboard(), parse_mode="HTML")
    await state.set_state(Registration.gender)


# ─── Step 3: Gender ────────────────────────────────────────────────────────────

@router.message(Registration.gender, F.text.in_([GENDER_MALE, GENDER_FEMALE]))
async def reg_gender(message: Message, state: FSMContext):
    gender = "male" if message.text == GENDER_MALE else "female"
    await state.update_data(gender=gender)
    await message.answer(ASK_LOOKING_FOR, reply_markup=looking_for_keyboard(), parse_mode="HTML")
    await state.set_state(Registration.looking_for)


@router.message(Registration.gender)
async def reg_gender_invalid(message: Message):
    await message.answer("❗ Пожалуйста, выбери вариант из кнопок.", reply_markup=gender_keyboard())


# ─── Step 4: Looking for ───────────────────────────────────────────────────────

@router.message(Registration.looking_for, F.text.in_([LOOKING_FOR_MALE, LOOKING_FOR_FEMALE, LOOKING_FOR_ANY]))
async def reg_looking_for(message: Message, state: FSMContext):
    mapping = {
        LOOKING_FOR_MALE: "male",
        LOOKING_FOR_FEMALE: "female",
        LOOKING_FOR_ANY: "any",
    }
    await state.update_data(looking_for=mapping[message.text])
    await message.answer(ASK_CITY, reply_markup=None, parse_mode="HTML")
    await state.set_state(Registration.city)


@router.message(Registration.looking_for)
async def reg_looking_for_invalid(message: Message):
    await message.answer("❗ Выбери из предложенных вариантов.", reply_markup=looking_for_keyboard())


# ─── Step 5: City ──────────────────────────────────────────────────────────────

@router.message(Registration.city, F.text)
async def reg_city(message: Message, state: FSMContext):
    city = message.text.strip()
    if len(city) < 2:
        await message.answer("❗ Введи название города.")
        return
    await state.update_data(city=city)
    await message.answer(ASK_PHOTO, parse_mode="HTML")
    await state.set_state(Registration.photo)


# ─── Step 6: Photo ─────────────────────────────────────────────────────────────

@router.message(Registration.photo, F.photo)
async def reg_photo(message: Message, state: FSMContext):
    file_id = message.photo[-1].file_id
    await state.update_data(photo_file_id=file_id)
    await message.answer(ASK_BIO, reply_markup=skip_keyboard(), parse_mode="HTML")
    await state.set_state(Registration.bio)


@router.message(Registration.photo, ~F.photo)
async def reg_photo_wrong(message: Message):
    await message.answer(PHOTO_WRONG_TYPE, parse_mode="HTML")


# ─── Step 7: Bio ───────────────────────────────────────────────────────────────

@router.message(Registration.bio, F.text)
async def reg_bio(message: Message, state: FSMContext, session: AsyncSession):
    bio = None if message.text == SKIP else message.text.strip()[:500]
    await _finish_registration(message, state, session, bio)


async def _finish_registration(message: Message, state: FSMContext, session: AsyncSession, bio: str | None):
    data = await state.get_data()
    user, _ = await get_or_create_user(session, message.from_user.id, message.from_user.username)

    await update_user(
        session,
        message.from_user.id,
        name=data["name"],
        age=data["age"],
        gender=data["gender"],
        looking_for=data["looking_for"],
        city=data["city"],
        bio=bio,
        is_registered=True,
        is_searching=True,
    )

    user_refreshed, _ = await get_or_create_user(session, message.from_user.id)
    await add_photo(session, user_refreshed.id, data["photo_file_id"], is_main=True)

    await state.clear()
    await message.answer(
        REGISTRATION_DONE.format(name=data["name"]),
        reply_markup=main_menu_keyboard(),
        parse_mode="HTML",
    )
