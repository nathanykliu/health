from datetime import date, timezone
from typing import Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator


class DiaryInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    sleep_date: date
    timezone: str
    into_bed_time: AwareDatetime
    tried_to_sleep_time: AwareDatetime
    minutes_to_fall_asleep: int = Field(ge=0, le=240, strict=True)
    awakening_count: int = Field(ge=0, le=20, strict=True)
    minutes_awake_overnight: int = Field(ge=0, strict=True)
    final_awakening_time: AwareDatetime
    out_of_bed_time: AwareDatetime
    sleep_quality: int = Field(ge=1, le=5, strict=True)
    context_tags: list[Literal['Late caffeine', 'Alcohol', 'Nap', 'Stress']] = Field(default_factory=list)
    comment: str | None = Field(default=None, max_length=500)

    @model_validator(mode='after')
    def check_night(self):
        try:
            zone = ZoneInfo(self.timezone)
        except (ZoneInfoNotFoundError, ValueError):
            raise ValueError('timezone must be an IANA time zone')
        times = [self.into_bed_time, self.tried_to_sleep_time,
                 self.final_awakening_time, self.out_of_bed_time]
        instants = [t.astimezone(timezone.utc) for t in times]
        if instants != sorted(instants) or instants[-1] == instants[0]:
            raise ValueError('Require bed <= try sleep <= final awakening <= out of bed, with positive time in bed')
        if self.final_awakening_time.astimezone(zone).date() != self.sleep_date:
            raise ValueError('sleep_date must be the local final-awakening date')
        if self.awakening_count == 0 and self.minutes_awake_overnight != 0:
            raise ValueError('minutes_awake_overnight must be 0 when awakening_count is 0')
        window = (instants[2] - instants[1]).total_seconds() / 60
        if self.minutes_to_fall_asleep + self.minutes_awake_overnight > window:
            raise ValueError('Reported awake minutes exceed the sleep window')
        self.context_tags = list(dict.fromkeys(self.context_tags))
        return self


def calculate(data: DiaryInput) -> dict:
    def minutes(end, start):
        return (end.astimezone(timezone.utc) - start.astimezone(timezone.utc)).total_seconds() / 60
    bed = minutes(data.out_of_bed_time, data.into_bed_time)
    window = minutes(data.final_awakening_time, data.tried_to_sleep_time)
    sleep = window - data.minutes_to_fall_asleep - data.minutes_awake_overnight
    return dict(time_in_bed_minutes=bed, sleep_window_minutes=window,
                perceived_sleep_minutes=sleep,
                sleep_efficiency_percent=int(sleep / bed * 100 + 0.5), calculation_version=1)
