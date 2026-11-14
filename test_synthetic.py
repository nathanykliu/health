import importlib.util
from pathlib import Path

import pytest
from pydantic import ValidationError
from app.schemas import DiaryInput, calculate

spec = importlib.util.spec_from_file_location('generator', Path(__file__).parents[1]/'scripts/generate_synthetic.py')
generator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(generator)


def test_reproducibility_and_references():
    data = generator.generate()
    assert data == generator.generate()
    users = {u['id'] for u in data['users']}
    assert len(users) == 3 and len(data['diaries']) == 42
    assert len(data['measurements']) == 33
    keys = {(d['user_id'], d['answers']['sleep_date']) for d in data['diaries']}
    assert len(keys) == 42
    for row in data['diaries']:
        assert row['user_id'] in users and row['is_synthetic']
        assert calculate(DiaryInput(**row['answers'])) == row['metrics']
    for row in data['measurements']:
        assert (row['user_id'], row['sleep_date']) in keys
        assert row['is_synthetic'] and row['source'] == 'synthetic_fixture'


def test_comparison_scenarios_and_missing_data():
    data = generator.generate()
    for row in data['comparisons']:
        delta = row['duration_difference_minutes']
        if row['scenario'] == 'missing_measurement':
            assert delta is None and row['measured_sleep_minutes'] is None
            assert not row['measurement_available']
        else:
            assert delta == row['perceived_sleep_minutes']-row['measured_sleep_minutes']
            if row['scenario'] == 'agreement': assert delta == 0
            if row['scenario'] == 'diary_higher': assert delta > 0
            if row['scenario'] == 'diary_lower': assert delta < 0
    # Nov 1 spans the autumn clock change in both US time zones.
    for row in data['diaries']:
        if row['answers']['sleep_date'] == '2026-11-01' and row['answers']['timezone'].startswith('America/'):
            assert row['metrics']['sleep_window_minutes'] >= 480


def test_invalid_cases_are_separate_and_rejected():
    for row in generator.generate()['invalid_cases']:
        with pytest.raises(ValidationError):
            DiaryInput(**row['answers'])


def test_committed_dataset_matches_generator():
    import json
    path = Path(__file__).parents[1]/'data/synthetic/dataset.json'
    assert json.loads(path.read_text()) == generator.generate()
