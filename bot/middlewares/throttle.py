from typing import Callable, Dict, Any, Awaitable
from aiogram import BaseMiddleware
from aiogram.types import TelegramObject
import redis.asyncio as aioredis
import time
from config import settings

# Shared Redis client
_redis: aioredis.Redis | None = None


def get_redis() -> aioredis.Redis:
    global _redis
    if _redis is None:
        _redis = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
    return _redis


class ThrottleMiddleware(BaseMiddleware):
    """
    Allows at most 1 action per RATE_LIMIT seconds per user.
    """
    RATE_LIMIT = 0.5  # seconds

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        user = data.get("event_from_user")
        if user is None:
            return await handler(event, data)

        redis = get_redis()
        key = f"throttle:{user.id}"
        last_time = await redis.get(key)

        if last_time:
            elapsed = time.time() - float(last_time)
            if elapsed < self.RATE_LIMIT:
                return  # Silently drop the event

        await redis.set(key, time.time(), ex=5)
        return await handler(event, data)
