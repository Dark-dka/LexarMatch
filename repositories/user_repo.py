from sqlalchemy import select, update, func, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from models.user import User
from models.like import Like
from models.photo import Photo
from datetime import datetime, timezone


async def get_user_by_telegram_id(session: AsyncSession, telegram_id: int) -> User | None:
    result = await session.execute(
        select(User).where(User.telegram_id == telegram_id).options(selectinload(User.photos))
    )
    return result.scalar_one_or_none()


async def get_or_create_user(session: AsyncSession, telegram_id: int, username: str | None = None) -> tuple[User, bool]:
    user = await get_user_by_telegram_id(session, telegram_id)
    if user:
        return user, False
    user = User(telegram_id=telegram_id, username=username)
    session.add(user)
    await session.flush()
    return user, True


async def update_user(session: AsyncSession, telegram_id: int, **kwargs) -> User | None:
    await session.execute(
        update(User).where(User.telegram_id == telegram_id).values(**kwargs)
    )
    await session.flush()
    return await get_user_by_telegram_id(session, telegram_id)


async def get_next_profile(
    session: AsyncSession,
    viewer: User,
    already_seen_ids: list[int],
) -> User | None:
    """
    Return the next unseen profile matching the viewer's gender filter.
    Excludes: viewer themselves, banned users, inactive searchers, already-seen users.
    VIP users are shown first.
    """
    # Determine gender filter
    gender_filter = []
    if viewer.looking_for and viewer.looking_for != "any":
        gender_filter.append(User.gender == viewer.looking_for)

    exclude_ids = already_seen_ids + [viewer.id]

    query = (
        select(User)
        .where(
            User.id.notin_(exclude_ids),
            User.is_banned == False,
            User.is_registered == True,
            User.is_searching == True,
            User.id != viewer.id,
            *gender_filter,
        )
        .options(selectinload(User.photos))
        .order_by(User.is_vip.desc(), func.random())
        .limit(1)
    )
    result = await session.execute(query)
    return result.scalar_one_or_none()


async def get_seen_user_ids(session: AsyncSession, viewer_id: int) -> list[int]:
    """Get list of user IDs that the viewer has already liked or disliked."""
    result = await session.execute(
        select(Like.to_user_id).where(Like.from_user_id == viewer_id)
    )
    return [row[0] for row in result.fetchall()]


async def add_photo(session: AsyncSession, user_id: int, file_id: str, is_main: bool = False) -> Photo:
    if is_main:
        await session.execute(
            update(Photo).where(Photo.user_id == user_id).values(is_main=False)
        )
    photo = Photo(user_id=user_id, file_id=file_id, is_main=is_main)
    session.add(photo)
    await session.flush()
    return photo


async def get_user_by_id(session: AsyncSession, user_id: int) -> User | None:
    result = await session.execute(
        select(User).where(User.id == user_id).options(selectinload(User.photos))
    )
    return result.scalar_one_or_none()


async def get_all_users(session: AsyncSession, limit: int = 50, offset: int = 0) -> list[User]:
    result = await session.execute(
        select(User).order_by(User.created_at.desc()).limit(limit).offset(offset)
    )
    return list(result.scalars().all())


async def get_stats(session: AsyncSession) -> dict:
    total_users = (await session.execute(select(func.count()).select_from(User))).scalar()
    active_users = (await session.execute(select(func.count()).select_from(User).where(User.is_active == True))).scalar()
    banned_users = (await session.execute(select(func.count()).select_from(User).where(User.is_banned == True))).scalar()
    return {"total": total_users, "active": active_users, "banned": banned_users}
