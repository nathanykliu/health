"""Run only against a disposable database: TEST_DATABASE_URL=... python -m pytest."""
import os
from uuid import uuid4

import pytest


@pytest.mark.skipif(not os.environ.get('TEST_DATABASE_URL'), reason='Disposable PostgreSQL URL not provided')
def test_postgresql_round_trip(monkeypatch):
    from fastapi.testclient import TestClient
    from sqlalchemy import create_engine, delete
    from sqlalchemy.orm import sessionmaker
    from app.main import app, db
    from app.models import Base, Diary, User
    from test_diary import sample

    engine = create_engine(os.environ['TEST_DATABASE_URL'])
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine)
    def test_db():
        with sessions() as session:
            yield session
    app.dependency_overrides[db] = test_db
    monkeypatch.setenv('DEV_API_KEY', 'integration-key')
    headers = {'X-Dev-Key': 'integration-key'}
    user_id = None
    try:
        with TestClient(app) as client:
            response = client.post('/users', json={'display_name': 'Test ' + str(uuid4())}, headers=headers)
            assert response.status_code == 201
            user_id = response.json()['id']
            route = f'/users/{user_id}/diaries'
            created = client.post(route, json=sample(), headers=headers)
            assert created.status_code == 201, created.text
            assert created.json()['sleep_efficiency_percent'] == 76
            assert client.post(route, json=sample(), headers=headers).status_code == 409
            # A new request uses a fresh session and reads the persisted row.
            history = client.get(route, headers=headers).json()
            assert len(history) == 1 and history[0]['perceived_sleep_minutes'] == 350
            updated = client.put(route + '/2026-11-02', json=sample(minutes_to_fall_asleep=20), headers=headers)
            assert updated.status_code == 200
            assert updated.json()['perceived_sleep_minutes'] == 360
            assert client.get(route, headers=headers).json()[0]['perceived_sleep_minutes'] == 360
            assert client.get(f'/users/{uuid4()}/diaries', headers=headers).status_code == 404
    finally:
        app.dependency_overrides.pop(db, None)
        if user_id:
            from uuid import UUID
            with sessions.begin() as session:
                session.execute(delete(Diary).where(Diary.user_id == UUID(user_id)))
                session.execute(delete(User).where(User.id == UUID(user_id)))
        engine.dispose()
