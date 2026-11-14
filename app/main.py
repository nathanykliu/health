import os
import secrets
from datetime import date
from uuid import UUID

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, select, text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import sessionmaker

from .models import User, Diary
from .schemas import DiaryInput, calculate

engine = create_engine(os.environ.get('DATABASE_URL', 'postgresql+psycopg://sleep:sleep@localhost:5432/sleep_checker'), pool_pre_ping=True)
Session = sessionmaker(bind=engine)
app = FastAPI(title='Sleep Checker — Task 4 prototype', version='0.1.0')
app.add_middleware(CORSMiddleware, allow_origins=os.environ.get('CORS_ORIGINS', 'http://localhost:5173').split(','), allow_methods=['GET', 'POST', 'PUT'], allow_headers=['Content-Type', 'X-Dev-Key'])


def authorize(x_dev_key: str = Header(default='')):
    key = os.environ.get('DEV_API_KEY', '')
    if not key:
        raise HTTPException(503, 'Set DEV_API_KEY before accessing prototype endpoints')
    if not secrets.compare_digest(key, x_dev_key):
        raise HTTPException(401, 'Invalid development key')


def db():
    with Session() as session:
        yield session


def serialize(row):
    return {c.name: getattr(row, c.name) for c in row.__table__.columns}


def require_user(session, user_id):
    if not session.get(User, user_id):
        raise HTTPException(404, 'User not found')


@app.get('/health')
def health(session=Depends(db)):
    try:
        session.execute(text('SELECT 1'))
    except SQLAlchemyError:
        raise HTTPException(503, 'Database unavailable')
    return {'status': 'ok'}


class UserInput(BaseModel):
    display_name: str = Field(min_length=1, max_length=100)


@app.post('/users', status_code=201, dependencies=[Depends(authorize)])
def create_user(body: UserInput, session=Depends(db)):
    user = User(display_name=body.display_name)
    session.add(user)
    session.commit()
    session.refresh(user)
    return serialize(user)


@app.post('/users/{user_id}/diaries', status_code=201, dependencies=[Depends(authorize)])
def create_diary(user_id: UUID, body: DiaryInput, session=Depends(db)):
    require_user(session, user_id)
    row = Diary(user_id=user_id, **body.model_dump(), **calculate(body))
    session.add(row)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(409, 'A diary already exists for this user and awakening date')
    session.refresh(row)
    return serialize(row)


@app.get('/users/{user_id}/diaries', dependencies=[Depends(authorize)])
def list_diaries(user_id: UUID, limit: int = Query(30, ge=1, le=100), session=Depends(db)):
    require_user(session, user_id)
    rows = session.scalars(select(Diary).where(Diary.user_id == user_id).order_by(Diary.sleep_date.desc()).limit(limit))
    return [serialize(row) for row in rows]


@app.put('/users/{user_id}/diaries/{sleep_date}', dependencies=[Depends(authorize)])
def update_diary(user_id: UUID, sleep_date: date, body: DiaryInput, session=Depends(db)):
    if body.sleep_date != sleep_date:
        raise HTTPException(422, 'Body and path sleep_date must match')
    row = session.scalar(select(Diary).where(Diary.user_id == user_id, Diary.sleep_date == sleep_date))
    if row is None:
        raise HTTPException(404, 'Diary not found')
    for key, value in {**body.model_dump(), **calculate(body)}.items():
        setattr(row, key, value)
    session.commit()
    session.refresh(row)
    return serialize(row)
