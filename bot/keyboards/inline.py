from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder


def discovery_keyboard(target_user_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="❤️ Лайк", callback_data=f"like:{target_user_id}"),
        InlineKeyboardButton(text="👎 Пропустить", callback_data=f"dislike:{target_user_id}"),
    )
    builder.row(
        InlineKeyboardButton(text="🚫 Жалоба", callback_data=f"report:{target_user_id}"),
    )
    return builder.as_markup()


def chat_control_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="❌ Завершить чат", callback_data="chat:stop"),
        InlineKeyboardButton(text="🚫 Жалоба", callback_data="chat:report"),
    )
    return builder.as_markup()


def vip_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="📩 Написать администратору", url="https://t.me/admin"),
    )
    return builder.as_markup()


def confirm_stop_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="✅ Да, завершить", callback_data="confirm_stop:yes"),
        InlineKeyboardButton(text="❌ Нет", callback_data="confirm_stop:no"),
    )
    return builder.as_markup()
