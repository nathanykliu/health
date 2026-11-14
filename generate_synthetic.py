"""Deterministic fictional fixtures; no clinical or population validity is claimed."""
import csv
import json
import random
import sys
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.schemas import DiaryInput, calculate

SEED = 6440


def uid(value):
    return str(uuid5(NAMESPACE_URL, 'sleep-checker-fictional/' + value))


def generate():
    rng = random.Random(SEED)
    users, diaries, measurements, comparisons = [], [], [], []
    zones = ['Asia/Ho_Chi_Minh', 'America/New_York', 'America/Los_Angeles']
    scenarios = ['agreement', 'diary_higher', 'diary_lower', 'missing_measurement', 'no_awakenings']
    for person, zone_name in enumerate(zones, 1):
        user_id = uid(str(person))
        users.append(dict(id=user_id, display_name=f'Synthetic participant {person:02}',
                          timezone=zone_name, is_synthetic=True))
        zone = ZoneInfo(zone_name)
        for day in range(14):
            sleep_date = date(2026, 10, 20) + timedelta(days=day)
            scenario = scenarios[day % len(scenarios)]
            tried = datetime.combine(sleep_date - timedelta(days=1), time(23), zone)
            bed = tried - timedelta(minutes=rng.randint(10, 40))
            final = datetime.combine(sleep_date, time(6, rng.choice([0, 15, 30, 45])), zone)
            out = final + timedelta(minutes=rng.randint(5, 30))
            awakenings = 0 if scenario == 'no_awakenings' else rng.randint(1, 4)
            body = DiaryInput(sleep_date=sleep_date, timezone=zone_name,
                into_bed_time=bed, tried_to_sleep_time=tried,
                minutes_to_fall_asleep=rng.randint(5, 45), awakening_count=awakenings,
                minutes_awake_overnight=0 if not awakenings else rng.randint(5, 60),
                final_awakening_time=final, out_of_bed_time=out, sleep_quality=rng.randint(1, 5),
                context_tags=[] if day % 2 == 0 else [rng.choice(['Late caffeine', 'Alcohol', 'Nap', 'Stress'])],
                comment=None if day % 2 == 0 else 'Fictional test record; not a real participant.')
            metrics = calculate(body)
            diary_id = uid(f'{person}/{sleep_date}/diary')
            diaries.append(dict(id=diary_id, user_id=user_id, is_synthetic=True,
                scenario=scenario, answers=body.model_dump(mode='json'), metrics=metrics))
            measured = None
            if scenario != 'missing_measurement':
                delta = {'agreement': 0, 'diary_higher': 60, 'diary_lower': -45, 'no_awakenings': 15}[scenario]
                measured = metrics['perceived_sleep_minutes'] - delta
                # A fictional device-style interval distinct from the diary interval.
                end = final.astimezone(timezone.utc)
                measurements.append(dict(id=uid(f'{person}/{sleep_date}/measurement'),
                    user_id=user_id, sleep_date=str(sleep_date), total_sleep_minutes=measured,
                    source='synthetic_fixture', is_synthetic=True,
                    sleep_start=(end-timedelta(minutes=measured)).isoformat(), sleep_end=end.isoformat()))
            comparisons.append(dict(user_id=user_id, sleep_date=str(sleep_date),
                is_synthetic=True, scenario=scenario,
                perceived_sleep_minutes=metrics['perceived_sleep_minutes'],
                measured_sleep_minutes=measured,
                duration_difference_minutes=None if measured is None else metrics['perceived_sleep_minutes']-measured,
                measurement_available=measured is not None))

    base = dict(diaries[0]['answers'])
    invalid = []
    for name, changes in [
        ('quality_out_of_range', {'sleep_quality': 6}),
        ('negative_latency', {'minutes_to_fall_asleep': -1}),
        ('zero_awakenings_nonzero_duration', {'awakening_count': 0, 'minutes_awake_overnight': 10}),
        ('awake_exceeds_window', {'minutes_awake_overnight': 1000}),
        ('missing_required_field', {'sleep_quality': None}),
        ('unknown_tag', {'context_tags': ['Unknown']}),
        ('comment_too_long', {'comment': 'x'*501}),
        ('naive_timestamp', {'into_bed_time': '2026-10-19T22:30:00'}),
        ('wrong_awakening_date', {'sleep_date': '2026-10-19'}),
    ]:
        invalid.append(dict(name=name, is_synthetic=True, expected_status=422, answers={**base, **changes}))
    return dict(metadata=dict(seed=SEED, is_synthetic=True,
        purpose='Software fixtures only; not real wearable or FHIR data; not clinically validated.',
        start_date='2026-10-20', end_date='2026-11-02',
        users=len(users), diaries=len(diaries), measurements=len(measurements),
        missing_measurements=sum(not x['measurement_available'] for x in comparisons)),
        users=users, diaries=diaries, measurements=measurements,
        comparisons=comparisons, invalid_cases=invalid)


def write(destination):
    data = generate()
    destination.mkdir(parents=True, exist_ok=True)
    (destination/'dataset.json').write_text(json.dumps(data, indent=2)+'\n')
    for name in ['users', 'measurements', 'comparisons', 'diaries']:
        rows = data[name]
        if name == 'diaries':
            rows = [{**{k:v for k,v in row.items() if k not in ('answers', 'metrics')},
                     **row['answers'], **row['metrics']} for row in rows]
        with (destination/f'{name}.csv').open('w', newline='') as file:
            writer = csv.DictWriter(file, fieldnames=list(rows[0]))
            writer.writeheader()
            for row in rows:
                writer.writerow({k:json.dumps(v) if isinstance(v, list) else v for k,v in row.items()})
    print(json.dumps(data['metadata'], indent=2))


if __name__ == '__main__':
    write(Path(__file__).resolve().parents[1]/'data'/'synthetic')
