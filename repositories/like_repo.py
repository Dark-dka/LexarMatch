from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from models.like import Like
from models.match import Match


async def add_like(session: AsyncSession, from_user_id: int, to_user_id: int) -> Like:
    like = Like(from_user_id=from_user_id, to_user_id=to_user_id)
    session.add(like)
    await session.flush()
    return like


async def check_mutual_like(session: AsyncSession, user_a_id: int, user_b_id: int) -> bool:
    """Returns True if user_b has already liked user_a (mutual like)."""
    result = await session.execute(
        select(Like).where(
            Like.from_user_id == user_b_id,
            Like.to_user_id == user_a_id,
        )
    )
    return result.scalar_one_or_none() is not None


async def has_liked(session: AsyncSession, from_user_id: int, to_user_id: int) -> bool:
    result = await session.execute(
        select(Like).where(
            Like.from_user_id == from_user_id,
            Like.to_user_id == to_user_id,
        )
    )
    return result.scalar_one_or_none() is not None


async def get_daily_like_count(session: AsyncSession, user_id: int) -> int:
    from datetime import datetime, timezone, timedelta
    today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    from sqlalchemy import func
    result = await session.execute(
        select(func.count()).select_from(Like).where(
            Like.from_user_id == user_id,
            Like.created_at >= today_start,
        )
    )
    return result.scalar() or 0
