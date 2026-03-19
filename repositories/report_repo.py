from sqlalchemy import select, func, update
from sqlalchemy.ext.asyncio import AsyncSession
from models.report import Report
from models.user import User


async def add_report(session: AsyncSession, from_user_id: int, to_user_id: int, reason: str | None = None) -> Report:
    report = Report(from_user_id=from_user_id, to_user_id=to_user_id, reason=reason)
    session.add(report)
    await session.flush()
    return report


async def get_report_count(session: AsyncSession, user_id: int) -> int:
    result = await session.execute(
        select(func.count()).select_from(Report).where(Report.to_user_id == user_id)
    )
    return result.scalar() or 0


async def ban_user(session: AsyncSession, user_id: int) -> None:
    await session.execute(
        update(User).where(User.id == user_id).values(is_banned=True, is_searching=False)
    )
    await session.flush()


async def get_all_reports(session: AsyncSession, limit: int = 50) -> list[Report]:
    result = await session.execute(
        select(Report).order_by(Report.created_at.desc()).limit(limit)
    )
    return list(result.scalars().all())
