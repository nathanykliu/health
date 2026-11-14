import pytest
from pydantic import ValidationError
from sqlalchemy.dialects import postgresql
from sqlalchemy.schema import CreateTable

from app.models import Base
from app.schemas import DiaryInput, calculate


def sample(**changes):
    data = dict(sleep_date='2026-11-02', timezone='Asia/Ho_Chi_Minh',
        into_bed_time='2026-11-01T22:30:00+07:00',
        tried_to_sleep_time='2026-11-01T23:00:00+07:00',
        final_awakening_time='2026-11-02T06:00:00+07:00',
        out_of_bed_time='2026-11-02T06:10:00+07:00',
        minutes_to_fall_asleep=30, awakening_count=2,
        minutes_awake_overnight=40, sleep_quality=3)
    return {**data, **changes}


def test_questionnaire_worked_example():
    result = calculate(DiaryInput(**sample()))
    assert [result[k] for k in ('time_in_bed_minutes', 'sleep_window_minutes',
        'perceived_sleep_minutes', 'sleep_efficiency_percent')] == [460, 420, 350, 76]


@pytest.mark.parametrize('changes', [
    {'awakening_count': 0}, {'minutes_to_fall_asleep': 241},
    {'minutes_awake_overnight': 500}, {'sleep_quality': 6},
    {'comment': 'x' * 501}, {'context_tags': ['Unknown']},
    {'timezone': 'Invalid/Zone'}, {'sleep_date': '2026-11-01'},
    {'into_bed_time': '2026-11-02T07:00:00+07:00'},
    {'into_bed_time': '2026-11-01T22:30:00'},
    {'awakening_count': True}, {'minutes_to_fall_asleep': 1.5},
])
def test_reject_invalid_entries(changes):
    with pytest.raises(ValidationError):
        DiaryInput(**sample(**changes))


def test_daylight_saving_elapsed_time():
    body = DiaryInput(**sample(timezone='America/New_York', sleep_date='2026-11-01',
        into_bed_time='2026-10-31T23:00:00-04:00',
        tried_to_sleep_time='2026-10-31T23:00:00-04:00',
        final_awakening_time='2026-11-01T07:00:00-05:00',
        out_of_bed_time='2026-11-01T07:00:00-05:00',
        awakening_count=0, minutes_awake_overnight=0, minutes_to_fall_asleep=0))
    assert calculate(body)['time_in_bed_minutes'] == 540


def test_zero_awakenings_and_optional_fields():
    body = DiaryInput(**sample(awakening_count=0, minutes_awake_overnight=0))
    assert body.comment is None and body.context_tags == []


def test_schema_compiles_for_postgresql():
    for table in Base.metadata.sorted_tables:
        sql = str(CreateTable(table).compile(dialect=postgresql.dialect()))
        assert 'CREATE TABLE' in sql


def test_api_key_and_invalid_payload(monkeypatch):
    from fastapi.testclient import TestClient
    from app.main import app
    monkeypatch.setenv('DEV_API_KEY', 'test-key')
    with TestClient(app) as client:
        assert client.post('/users', json={'display_name': 'Demo'}).status_code == 401
        response = client.post('/users/00000000-0000-0000-0000-000000000001/diaries',
            json=sample(sleep_quality=6), headers={'X-Dev-Key': 'test-key'})
        assert response.status_code == 422
