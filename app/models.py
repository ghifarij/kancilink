"""Database tables, written as Python classes (like a Prisma schema).

Alembic reads these classes to generate migrations, and the app uses them
to read and write rows. Changing a class here does NOT change the database:
you also need a migration (see README, "Database migrations").
"""

from datetime import datetime

from sqlalchemy import DateTime, String, Text, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

CODE_LENGTH = 8


class Base(DeclarativeBase):
    """Parent of every table class. It collects them all in Base.metadata."""


class Link(Base):
    __tablename__ = "links"

    id: Mapped[int] = mapped_column(primary_key=True)
    # unique=True makes Postgres refuse a second row with the same code.
    # That refusal is what makes the retry in links.py safe.
    code: Mapped[str] = mapped_column(String(CODE_LENGTH), unique=True)
    target_url: Mapped[str] = mapped_column(Text)
    # server_default: Postgres fills in the time, not Python.
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
