from sqlalchemy import select, update, or_, and_
from sqlalchemy.ext.asyncio import AsyncSession
from models.match import Match


async def create_match(session: AsyncSession, user1_id: int, user2_id: int) -> Match:
    match = Match(user1_id=user1_id, user2_id=user2_id, is_active=True)
    session.add(match)
    await session.flush()
    return match


async def get_active_match(session: AsyncSession, user_id: int) -> Match | None:
    result = await session.execute(
        select(Match).where(
            Match.is_active == True,
            or_(Match.user1_id == user_id, Match.user2_id == user_id),
        )
    )
    return result.scalar_one_or_none()


async def close_match(session: AsyncSession, match_id: int) -> None:
    await session.execute(
        update(Match).where(Match.id == match_id).values(is_active=False)
    )
    await session.flush()


async def get_partner_id(match: Match, user_id: int) -> int:
    return match.user2_id if match.user1_id == user_id else match.user1_id


async def get_match_count(session: AsyncSession) -> int:
    from sqlalchemy import func
    result = await session.execute(
        select(func.count()).select_from(Match)
    )
    return result.scalar() or 0
