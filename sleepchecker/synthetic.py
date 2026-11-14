"""synthetic sleep data: the 'device' night made on every save, and the demo account's diary answers"""
import random
from datetime import date, time


def device_sleep_minutes(user_id: int, night: date, sleep_window_minutes: int) -> int:
    """minutes a wearable would have scored as asleep inside the user's sleep window.

    seeded by user and date, so re-saving the same night gives the same device number
    (editing answers can't "re-roll" it), while fixing a wrong bedtime still moves it.
    """
    rng = random.Random(f"{user_id}:{night.isoformat()}")
    minutes_to_fall_asleep = min(max(rng.gauss(15, 8), 2), 60)
    share_awake_overnight = min(max(rng.gauss(0.08, 0.03), 0.0), 0.3)
    asleep = sleep_window_minutes - minutes_to_fall_asleep - share_awake_overnight * sleep_window_minutes
    return max(0, round(asleep))


def _clock(minutes: int) -> time:
    minutes %= 24 * 60
    return time(minutes // 60, minutes % 60)


def demo_check_in(rng: random.Random) -> dict:
    """one plausible morning's answers for someone who tends to underestimate their sleep"""
    tried_to_sleep = 23 * 60 + 15 + round(rng.gauss(0, 25))
    final_awakening = tried_to_sleep + round(rng.gauss(430, 30))
    awakening_count = rng.choice([0, 1, 1, 2, 2, 3])
    minutes_to_fall_asleep = min(max(round(rng.gauss(40, 12)), 5), 90)
    minutes_awake_overnight = min(max(round(rng.gauss(25 * awakening_count, 8)), 5), 120) if awakening_count else 0
    perceived = final_awakening - tried_to_sleep - minutes_to_fall_asleep - minutes_awake_overnight
    sleep_quality = min(max(round(1 + (perceived - 300) / 40 + rng.gauss(0, 0.7)), 1), 5)
    return {
        "into_bed_time": _clock(tried_to_sleep - rng.randint(5, 30)),
        "tried_to_sleep_time": _clock(tried_to_sleep),
        "minutes_to_fall_asleep": minutes_to_fall_asleep,
        "awakening_count": awakening_count,
        "minutes_awake_overnight": minutes_awake_overnight,
        "final_awakening_time": _clock(final_awakening),
        "out_of_bed_time": _clock(final_awakening + rng.randint(5, 25)),
        "sleep_quality": sleep_quality,
        "context_tags": rng.sample(["Late caffeine", "Alcohol", "Nap", "Stress"], rng.choice([0, 0, 1, 2])),
        "comment": "",
    }
