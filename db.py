"""database connection and the three tables: users, sleep_entries, device_sleep"""
import os
from datetime import date, datetime, time

from sqlalchemy import JSON, Date, DateTime, ForeignKey, String, Time, UniqueConstraint, create_engine, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker
from sqlalchemy.pool import NullPool

# neon and most hosts hand out "postgresql://" urls; sqlalchemy needs the psycopg driver named
database_url = os.environ["DATABASE_URL"].replace("postgres://", "postgresql://", 1)
database_url = database_url.replace("postgresql://", "postgresql+psycopg://", 1)

# serverless functions come and go, so open a fresh connection per request instead of pooling
engine = create_engine(database_url, poolclass=NullPool)
SessionLocal = sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(100))


class SleepEntry(Base):
    """one morning check-in: the user's answers plus the metrics computed from them"""

    __tablename__ = "sleep_entries"
    __table_args__ = (UniqueConstraint("user_id", "diary_date"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    diary_date: Mapped[date] = mapped_column(Date)  # the morning the user woke up

    # answers, items 1-10 of the spec
    into_bed_time: Mapped[time] = mapped_column(Time)
    tried_to_sleep_time: Mapped[time] = mapped_column(Time)
    minutes_to_fall_asleep: Mapped[int]
    awakening_count: Mapped[int]
    minutes_awake_overnight: Mapped[int]
    final_awakening_time: Mapped[time] = mapped_column(Time)
    out_of_bed_time: Mapped[time] = mapped_column(Time)
    sleep_quality: Mapped[int]
    context_tags: Mapped[list[str]] = mapped_column(JSON, default=list)
    comment: Mapped[str] = mapped_column(String(500), default="")

    # computed when the entry is saved
    time_in_bed_minutes: Mapped[int]
    sleep_window_minutes: Mapped[int]
    perceived_sleep_minutes: Mapped[int]
    sleep_efficiency_percent: Mapped[int]

    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class DeviceSleep(Base):
    """what the 'device' measured for a night; synthetic for now (see synthetic.py)"""

    __tablename__ = "device_sleep"
    __table_args__ = (UniqueConstraint("user_id", "night_date"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    night_date: Mapped[date] = mapped_column(Date)
    sleep_minutes: Mapped[int]


def create_tables():
    Base.metadata.create_all(engine)
