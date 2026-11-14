# SleepChecker

A web app that puts how you *think* you slept next to how you *actually* slept. Each morning you do a one-minute check-in; the app saves it, pairs it with that night's device data, and shows the gap.

React + TypeScript front end, FastAPI + SQLAlchemy back end, PostgreSQL database. Both halves deploy together as one Vercel project, with the database on Neon.

## What's in the repo

| File | What it does |
| --- | --- |
| `main.py` | FastAPI app: register/login (JWT), save and read check-ins, history. Also serves the built React app. |
| `db.py` | Database connection and the three tables: `users`, `sleep_entries`, `device_sleep`. |
| `sleep.py` | The check-in fields and their ranges, the "impossible night" checks, the four computed metrics, and the comparison stats. |
| `synthetic.py` | Synthetic data: the device night made on every save, and the demo account's diary answers. |
| `seed_demo.py` | Creates (or resets) the demo account with 21 nights ending yesterday. |
| `frontend/src/` | `App.tsx` (login + navigation), `CheckIn.tsx`, `Result.tsx`, `History.tsx`, `api.ts` (fetch + formatting), `styles.css`. |

## API

All routes are under `/api`. Everything except register and login needs `Authorization: Bearer <token>`.

| Method and path | Does |
| --- | --- |
| `POST /api/register` | `{name, email, password}` → `{token, name}` |
| `POST /api/login` | `{email, password}` → `{token, name}` |
| `PUT /api/entries/{YYYY-MM-DD}` | Create or update that night's check-in (the 10 spec fields) → comparison |
| `GET /api/entries/{YYYY-MM-DD}` | That night's answers and comparison (404 if not logged) |
| `GET /api/entries` | History, newest first |

The date is the morning the user woke up. Interactive docs run at `/docs` when the server is up.

## Run it locally

You need Python 3.12+, Node 18+, and a Postgres database (local, or a free Neon one).

```bash
pip install -r requirements.txt
export DATABASE_URL="postgresql://user:password@localhost:5432/sleepchecker"
export JWT_SECRET="$(python -c 'import secrets; print(secrets.token_hex(32))')"

python seed_demo.py              # optional: demo@example.com / sleepdemo
uvicorn main:app --reload        # API on http://localhost:8000

cd frontend && npm install && npm run dev   # app on http://localhost:5173
```

Tables are created automatically on first start. To check the production setup instead of the dev server, run `npm run build` in `frontend/` and open http://localhost:8000; FastAPI then serves the built app itself.

## Deploy to Vercel with Neon

1. Push this folder to a GitHub repo.
2. In Vercel, **Add New → Project**, import the repo, and leave the root directory as the repo root. Vercel detects FastAPI from `requirements.txt` and `main.py`; `vercel.json` builds the React app first.
3. In the project's **Storage** tab, add a **Neon** Postgres database and connect it to the project. This adds a `DATABASE_URL` environment variable. If yours has another name, add `DATABASE_URL` yourself using Neon's pooled connection string.
4. In **Settings → Environment Variables**, add `JWT_SECRET` (a long random string, e.g., from the command above).
5. Deploy. To load the demo account, run `python seed_demo.py` on your computer with `DATABASE_URL` set to the Neon connection string.

If the Vercel build ever fails at the `npm` step, run `npm run build` in `frontend/` locally, remove `frontend/dist/` from `.gitignore`, commit the built folder, and delete the `buildCommand` line from `vercel.json`.

## How the numbers work

**Computed on every save** (stored with the answers; clock times roll past midnight):

| Metric | Formula |
| --- | --- |
| Time in bed | out of bed − into bed |
| Sleep window | final awakening − tried to sleep |
| Perceived total sleep | sleep window − minutes to fall asleep − minutes awake overnight |
| Sleep efficiency | perceived total sleep ÷ time in bed × 100, rounded |

**Impossible nights are rejected:** times must run in order (into bed → tried to sleep → final wake-up → out of bed), and time to fall asleep plus time awake can't exceed the sleep window. Field ranges follow the spec table (0–240 min, 0–20 awakenings, 1–5 quality, 500-character comment). When awakenings is 0, time awake is hidden and saved as 0.

**Device data is synthetic.** On each save, `synthetic.py` generates the minutes a wearable would score as asleep inside the user's sleep window (a typical 15 minutes to fall asleep and about 8% awake overnight, with random variation). It's seeded by user and date, so re-saving the same night gives the same device number. Editing your answers can't "re-roll" it, but fixing a wrong bedtime still moves it.

**Result screen** (over the 14 nights ending on the night shown):

- Gap = perceived − device. Negative means you slept more than it felt.
- Average gap and "nights within 30 min" count only nights that have a check-in.
- "Quality rating tracks device" is the correlation between the 1–5 rating and device sleep. The labels are Strongly (≥ 0.5), Moderately (≥ 0.3), Weakly (≥ 0.1) and Not at all, which are Cohen's usual cutoffs. It needs at least 5 nights.
