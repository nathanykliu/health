"""sleepchecker api: accounts, check-ins, comparisons; also serves the built react app"""
import os
from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from db import SessionLocal, User, create_tables
from sleep import CheckIn, history, night_result, save_entry

JWT_SECRET = os.environ["JWT_SECRET"]
FRONTEND_DIR = "frontend/dist"


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_tables()  # no-op once the tables exist
    yield


app = FastAPI(title="SleepChecker", lifespan=lifespan)


def get_db():
    with SessionLocal() as db:
        yield db


def current_user(authorization: str = Header(""), db: Session = Depends(get_db)) -> User:
    try:
        claims = jwt.decode(authorization.removeprefix("Bearer "), JWT_SECRET, algorithms=["HS256"])
        user = db.get(User, int(claims["sub"]))
    except (jwt.PyJWTError, KeyError, ValueError):
        user = None
    if user is None:
        raise HTTPException(401, "Please log in again.")
    return user


def session_for(user: User) -> dict:
    expires = datetime.now(timezone.utc) + timedelta(days=30)
    token = jwt.encode({"sub": str(user.id), "exp": expires}, JWT_SECRET, algorithm="HS256")
    return {"token": token, "name": user.name}


# ---- accounts ----

EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class Register(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    email: str = Field(pattern=EMAIL_PATTERN, max_length=254)
    password: str = Field(min_length=8, max_length=72)


class Login(BaseModel):
    email: str
    password: str


@app.post("/api/register")
def register(body: Register, db: Session = Depends(get_db)):
    email = body.email.strip().lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "An account with that email already exists.")
    password_hash = bcrypt.hashpw(body.password.encode()[:72], bcrypt.gensalt()).decode()
    user = User(name=body.name.strip(), email=email, password_hash=password_hash)
    db.add(user)
    db.commit()
    return session_for(user)


@app.post("/api/login")
def login(body: Login, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == body.email.strip().lower()))
    if user is None or not bcrypt.checkpw(body.password.encode()[:72], user.password_hash.encode()):
        raise HTTPException(401, "Wrong email or password.")
    return session_for(user)


# ---- check-ins ----

@app.get("/api/entries")
def list_entries(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return history(db, user.id)


@app.get("/api/entries/{diary_date}")
def get_entry(diary_date: date, user: User = Depends(current_user), db: Session = Depends(get_db)):
    result = night_result(db, user.id, diary_date)
    if result is None:
        raise HTTPException(404, "No check-in for that night yet.")
    return result


@app.put("/api/entries/{diary_date}")
def put_entry(diary_date: date, answers: CheckIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if diary_date > date.today() + timedelta(days=1):  # one day of slack for time zones ahead of the server
        raise HTTPException(422, "You can't log a night that hasn't happened yet.")
    try:
        save_entry(db, user.id, diary_date, answers)
    except ValueError as problem:
        raise HTTPException(422, str(problem))
    return night_result(db, user.id, diary_date)


# the built react app; api routes above take priority
if os.path.isdir(FRONTEND_DIR):
    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
