"""check-in rules, the four computed metrics, and the comparison shown on the result screen"""
import statistics
from datetime import date, time, timedelta
from typing import Literal

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from db import DeviceSleep, SleepEntry
from synthetic import device_sleep_minutes


class CheckIn(BaseModel):
    """the ten check-in items, with the ranges from the spec"""

    into_bed_time: time
    tried_to_sleep_time: time
    minutes_to_fall_asleep: int = Field(ge=0, le=240)
    awakening_count: int = Field(ge=0, le=20)
    minutes_awake_overnight: int = Field(0, ge=0)
    final_awakening_time: time
    out_of_bed_time: time
    sleep_quality: int = Field(ge=1, le=5)
    context_tags: list[Literal["Late caffeine", "Alcohol", "Nap", "Stress"]] = []
    comment: str = Field("", max_length=500)


def _minutes_after(start: time, end: time) -> int:
    """clock minutes from start to end, rolling past midnight (11:30 PM -> 6:30 AM = 420)"""
    return ((end.hour * 60 + end.minute) - (start.hour * 60 + start.minute)) % (24 * 60)


def compute_metrics(answers: CheckIn) -> dict:
    """the four metrics from the spec; raises ValueError for an impossible night"""
    to_tried = _minutes_after(answers.into_bed_time, answers.tried_to_sleep_time)
    to_final = _minutes_after(answers.into_bed_time, answers.final_awakening_time)
    to_out = _minutes_after(answers.into_bed_time, answers.out_of_bed_time)
    if not to_tried < to_final <= to_out:
        raise ValueError("Those times are out of order. They should run: into bed, tried to sleep, final wake-up, out of bed.")

    sleep_window = to_final - to_tried
    if answers.minutes_to_fall_asleep + answers.minutes_awake_overnight > sleep_window:
        raise ValueError("Time to fall asleep plus time awake overnight is longer than the time from trying to sleep to your final wake-up.")

    perceived = sleep_window - answers.minutes_to_fall_asleep - answers.minutes_awake_overnight
    return {
        "time_in_bed_minutes": to_out,
        "sleep_window_minutes": sleep_window,
        "perceived_sleep_minutes": perceived,
        "sleep_efficiency_percent": round(perceived * 100 / to_out),
    }


def save_entry(db: Session, user_id: int, diary_date: date, answers: CheckIn) -> None:
    """create or update the night's entry, then make the matching synthetic device night"""
    if answers.awakening_count == 0:
        answers.minutes_awake_overnight = 0  # spec: hidden and set to 0 when item 4 is 0
    metrics = compute_metrics(answers)

    entry = db.scalar(select(SleepEntry).where(SleepEntry.user_id == user_id, SleepEntry.diary_date == diary_date))
    if entry is None:
        entry = SleepEntry(user_id=user_id, diary_date=diary_date)
        db.add(entry)
    for field, value in {**answers.model_dump(), **metrics}.items():
        setattr(entry, field, value)

    device = db.scalar(select(DeviceSleep).where(DeviceSleep.user_id == user_id, DeviceSleep.night_date == diary_date))
    if device is None:
        device = DeviceSleep(user_id=user_id, night_date=diary_date)
        db.add(device)
    device.sleep_minutes = device_sleep_minutes(user_id, diary_date, metrics["sleep_window_minutes"])
    db.commit()


def _nights(db: Session, user_id: int, first: date | None = None, last: date | None = None):
    """(entry, device minutes) pairs, newest first"""
    query = (
        select(SleepEntry, DeviceSleep.sleep_minutes)
        .join(DeviceSleep, (DeviceSleep.user_id == SleepEntry.user_id) & (DeviceSleep.night_date == SleepEntry.diary_date))
        .where(SleepEntry.user_id == user_id)
        .order_by(SleepEntry.diary_date.desc())
    )
    if first and last:
        query = query.where(SleepEntry.diary_date.between(first, last))
    return db.execute(query).all()


def _quality_tracks_device(nights) -> str | None:
    """how closely the 1-5 rating rises and falls with device sleep (cohen's 0.1 / 0.3 / 0.5 cutoffs)"""
    if len(nights) < 5:
        return None
    try:
        r = statistics.correlation([e.sleep_quality for e, _ in nights], [d for _, d in nights])
    except statistics.StatisticsError:  # every rating (or device value) identical
        return "Not at all"
    return "Strongly" if r >= 0.5 else "Moderately" if r >= 0.3 else "Weakly" if r >= 0.1 else "Not at all"


def night_result(db: Session, user_id: int, diary_date: date) -> dict | None:
    """everything the result screen shows for one night, with the 14 nights ending on it"""
    window = _nights(db, user_id, diary_date - timedelta(days=13), diary_date)
    by_date = {entry.diary_date: (entry, device) for entry, device in window}
    if diary_date not in by_date:
        return None

    entry, device = by_date[diary_date]
    gaps = [e.perceived_sleep_minutes - d for e, d in window]
    trend = []
    for offset in range(13, -1, -1):
        day = diary_date - timedelta(days=offset)
        e, d = by_date.get(day, (None, None))
        trend.append({"date": day, "felt": e and e.perceived_sleep_minutes, "device": d})

    return {
        "diary_date": diary_date,
        "entry": CheckIn.model_validate(entry, from_attributes=True).model_dump(),
        "perceived_sleep_minutes": entry.perceived_sleep_minutes,
        "device_sleep_minutes": device,
        "gap_minutes": entry.perceived_sleep_minutes - device,
        "trend": trend,
        "average_gap_minutes": round(statistics.mean(gaps)),
        "nights_within_30": sum(abs(gap) <= 30 for gap in gaps),
        "nights_with_data": len(gaps),
        "quality_tracks_device": _quality_tracks_device(window),
    }


def history(db: Session, user_id: int) -> list[dict]:
    return [
        {
            "diary_date": entry.diary_date,
            "perceived_sleep_minutes": entry.perceived_sleep_minutes,
            "device_sleep_minutes": device,
            "gap_minutes": entry.perceived_sleep_minutes - device,
            "sleep_quality": entry.sleep_quality,
        }
        for entry, device in _nights(db, user_id)
    ]
