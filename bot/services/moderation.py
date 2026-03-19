import logging
from aiogram import Bot
from sqlalchemy.ext.asyncio import AsyncSession
from repositories.report_repo import get_report_count, ban_user
from bot.texts import USER_BANNED_AUTO
from config import settings

logger = logging.getLogger(__name__)


async def check_and_ban(session: AsyncSession, user_id: int, bot: Bot | None = None) -> bool:
    """
    Check report count for user_id; if >= threshold, auto-ban them.
    Returns True if banned.
    """
    count = await get_report_count(session, user_id)
    if count >= settings.REPORT_THRESHOLD:
        await ban_user(session, user_id)
        logger.info(f"Auto-banned user_id={user_id} after {count} reports.")

        # Optionally notify the banned user
        if bot:
            from repositories.user_repo import get_user_by_id
            user = await get_user_by_id(session, user_id)
            if user:
                try:
                    await bot.send_message(user.telegram_id, USER_BANNED_AUTO, parse_mode="HTML")
                except Exception as e:
                    logger.warning(f"Could not notify banned user {user.telegram_id}: {e}")
        return True
    return False
