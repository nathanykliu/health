from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import Column, String, Integer, Float, DateTime, Date, ForeignKey, CheckConstraint, UniqueConstraint, Boolean
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import declarative_base

Base = declarative_base()


def now():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = 'users'
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    display_name = Column(String(100), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=now)


class Diary(Base):
    __tablename__ = 'sleep_diaries'
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey('users.id'), nullable=False)
    sleep_date = Column(Date, nullable=False)
    timezone = Column(String(100), nullable=False)
    into_bed_time = Column(DateTime(timezone=True), nullable=False)
    tried_to_sleep_time = Column(DateTime(timezone=True), nullable=False)
    final_awakening_time = Column(DateTime(timezone=True), nullable=False)
    out_of_bed_time = Column(DateTime(timezone=True), nullable=False)
    minutes_to_fall_asleep = Column(Integer, nullable=False)
    awakening_count = Column(Integer, nullable=False)
    minutes_awake_overnight = Column(Integer, nullable=False)
    sleep_quality = Column(Integer, nullable=False)
    context_tags = Column(JSONB, nullable=False, default=list)
    comment = Column(String(500))
    time_in_bed_minutes = Column(Float, nullable=False)
    sleep_window_minutes = Column(Float, nullable=False)
    perceived_sleep_minutes = Column(Float, nullable=False)
    sleep_efficiency_percent = Column(Integer, nullable=False)
    calculation_version = Column(Integer, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=now)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=now, onupdate=now)
    __table_args__ = (
        UniqueConstraint('user_id', 'sleep_date', name='uq_diary_user_date'),
        CheckConstraint('minutes_to_fall_asleep BETWEEN 0 AND 240'),
        CheckConstraint('awakening_count BETWEEN 0 AND 20'),
        CheckConstraint('minutes_awake_overnight >= 0'),
        CheckConstraint('awakening_count <> 0 OR minutes_awake_overnight = 0'),
        CheckConstraint('sleep_quality BETWEEN 1 AND 5'),
        CheckConstraint('into_bed_time <= tried_to_sleep_time AND tried_to_sleep_time <= final_awakening_time AND final_awakening_time <= out_of_bed_time AND out_of_bed_time > into_bed_time'),
        CheckConstraint('time_in_bed_minutes > 0 AND sleep_window_minutes >= 0 AND perceived_sleep_minutes >= 0'),
        CheckConstraint('sleep_efficiency_percent BETWEEN 0 AND 100'),
    )


class Measurement(Base):
    __tablename__ = 'sleep_measurements'
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey('users.id'), nullable=False)
    sleep_date = Column(Date, nullable=False)
    total_sleep_minutes = Column(Float, nullable=False)
    source = Column(String(100), nullable=False)
    is_synthetic = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=now)
    __table_args__ = (UniqueConstraint('user_id', 'sleep_date'), CheckConstraint('total_sleep_minutes >= 0'))
