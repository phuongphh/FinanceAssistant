"""Create a user's keeper row without breaking the message being handled."""
from __future__ import annotations

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession


async def get_or_create(db: AsyncSession, model, user_id, **values):
    """Return ``(row, created)`` for a table with one row per user.

    Two messages from one user are handled concurrently, so both can find the
    row missing. The savepoint keeps the losing insert from invalidating the
    whole transaction; that caller then reads the winner's row.
    """
    row = await db.get(model, user_id)
    if row is not None:
        return row, False
    row = model(user_id=user_id, **values)
    try:
        async with db.begin_nested():
            db.add(row)
    except IntegrityError:
        return await db.get(model, user_id), False
    return row, True
