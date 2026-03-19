import logging
from aiogram import Bot
from models.match import Match
from models.user import User
from bot.texts import MATCH_NOTIFICATION
from bot.keyboards.reply import main_menu_keyboard

logger = logging.getLogger(__name__)


async def notify_match(bot: Bot, match: Match, viewer: User, target: User):
    """
    Send match notification to both users.
    viewer liked target → mutual match found.
    """
    # Notify viewer: target liked them back
    try:
        await bot.send_message(
            viewer.telegram_id,
            MATCH_NOTIFICATION.format(name=target.name, city=target.city or "неизвестно"),
            parse_mode="HTML",
            reply_markup=main_menu_keyboard(),
        )
    except Exception as e:
        logger.warning(f"Could not notify viewer {viewer.telegram_id}: {e}")

    # Notify target: viewer liked them (it's now mutual)
    try:
        await bot.send_message(
            target.telegram_id,
            MATCH_NOTIFICATION.format(name=viewer.name, city=viewer.city or "неизвестно"),
            parse_mode="HTML",
            reply_markup=main_menu_keyboard(),
        )
    except Exception as e:
        logger.warning(f"Could not notify target {target.telegram_id}: {e}")
