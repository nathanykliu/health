"""create or reset the demo account with three weeks of synthetic nights ending yesterday.

run with the same DATABASE_URL the app uses:  python seed_demo.py
"""
import random
from datetime import date, timedelta

import bcrypt
from sqlalchemy import delete, select

from db import DeviceSleep, SessionLocal, SleepEntry, User, create_tables
from sleep import CheckIn, save_entry
from synthetic import demo_check_in

DEMO_NAME, DEMO_EMAIL, DEMO_PASSWORD = "Nathan", "demo@example.com", "sleepdemo"
NIGHTS = 21

create_tables()
with SessionLocal() as db:
    user = db.scalar(select(User).where(User.email == DEMO_EMAIL))
    if user is None:
        user = User(name=DEMO_NAME, email=DEMO_EMAIL, password_hash="")
        db.add(user)
    user.password_hash = bcrypt.hashpw(DEMO_PASSWORD.encode(), bcrypt.gensalt()).decode()
    db.commit()

    db.execute(delete(SleepEntry).where(SleepEntry.user_id == user.id))
    db.execute(delete(DeviceSleep).where(DeviceSleep.user_id == user.id))
    db.commit()

    # today is left open so a live check-in can be demoed
    rng = random.Random(42)
    for days_ago in range(NIGHTS, 0, -1):
        save_entry(db, user.id, date.today() - timedelta(days=days_ago), CheckIn(**demo_check_in(rng)))

print(f"Demo account ready: {DEMO_EMAIL} / {DEMO_PASSWORD} ({NIGHTS} nights)")
