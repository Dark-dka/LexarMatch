from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove
from bot.texts import (
    GENDER_MALE, GENDER_FEMALE,
    LOOKING_FOR_MALE, LOOKING_FOR_FEMALE, LOOKING_FOR_ANY,
    SKIP, BACK,
)

remove_keyboard = ReplyKeyboardRemove()


def main_menu_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🔍 Смотреть анкеты"), KeyboardButton(text="👤 Мой профиль")],
            [KeyboardButton(text="💬 Мои чаты"), KeyboardButton(text="⭐️ VIP")],
            [KeyboardButton(text="⚙️ Настройки")],
        ],
        resize_keyboard=True,
        one_time_keyboard=False,
    )


def gender_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=GENDER_MALE), KeyboardButton(text=GENDER_FEMALE)],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def looking_for_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=LOOKING_FOR_MALE), KeyboardButton(text=LOOKING_FOR_FEMALE)],
            [KeyboardButton(text=LOOKING_FOR_ANY)],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def skip_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=SKIP)]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def yes_no_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Да ✅"), KeyboardButton(text="Нет ❌")],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def profile_edit_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="✏️ Имя"), KeyboardButton(text="🎂 Возраст")],
            [KeyboardButton(text="🏙 Город"), KeyboardButton(text="📝 О себе")],
            [KeyboardButton(text="📸 Фото"), KeyboardButton(text="🔎 Поиск вкл/выкл")],
            [KeyboardButton(text=BACK)],
        ],
        resize_keyboard=True,
    )


def report_reason_keyboard(reasons: list[str]) -> ReplyKeyboardMarkup:
    rows = [[KeyboardButton(text=r)] for r in reasons]
    rows.append([KeyboardButton(text=BACK)])
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True, one_time_keyboard=True)


def admin_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📊 Статистика"), KeyboardButton(text="📋 Последние жалобы")],
            [KeyboardButton(text="🚫 Бан пользователя"), KeyboardButton(text="✅ Разбан пользователя")],
            [KeyboardButton(text=BACK)],
        ],
        resize_keyboard=True,
    )
