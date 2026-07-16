# Plate — Backend

Django + Django REST Framework API for Plate, the meal-tracking module built for the Fitshield assessment. Users log meals; the API tracks calories/macros against a daily goal, with filtering, a daily summary, and multi-day trends.

**Live API**: https://plate-backend-268a.onrender.com/api/meals/
**Frontend repo**: https://github.com/dharmik2003/Plate-Frontend

---

## Tech Stack

- Django 6 + Django REST Framework
- PostgreSQL (hosted on Supabase)
- Docker + docker-compose for local dev
- Deployed on Render (Docker runtime)

---

## Local Setup

**Requirements**: Docker Desktop installed and running.

```bash
git clone https://github.com/dharmik2003/Plate-Backend.git
cd Plate-Backend
cp .env.example .env
```

Open `.env` and fill in your own values (see [Environment Variables](#environment-variables) below — at minimum you need a Postgres `DATABASE_URL`, e.g. from a free Supabase project).

```bash
docker compose up --build
```

That's it — on startup the container automatically:
1. Runs `python manage.py migrate`
2. Runs `python manage.py seed_meals` (loads `seed_meals.json`, skips if data already exists — safe to rerun)
3. Starts the server

API is live at `http://localhost:8000/api/`.

### Running without Docker (optional)
```bash
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Mac/Linux
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_meals
python manage.py runserver
```

---

## Environment Variables

See `.env.example` for the full list. Summary:

| Variable | Description |
|---|---|
| `DEBUG` | `True` locally, `False` in production |
| `SECRET_KEY` | Django secret key — generate your own, never reuse the example |
| `DATABASE_URL` | Postgres connection string, e.g. `postgresql://user:pass@host:5432/dbname`. **If your password has special characters like `@` or `$`, they must be percent-encoded** (`@` → `%40`, `$` → `%24`) |
| `DAILY_GOAL_KCAL` | Daily calorie goal used by `/summary/` and `/trends/`. Default `2000` |
| `ALLOWED_ORIGINS` | Comma-separated list of frontend origins allowed by CORS, e.g. `http://localhost:5173,https://plate-frontend.onrender.com` |
| `ALLOWED_HOSTS` | Comma-separated list of hosts Django will serve, `*` for simplicity in this assessment |

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/meals/` | Create a meal |
| `GET` | `/api/meals/?date=&tag=&search=&page=` | List meals, filters are combinable, paginated (10/page) |
| `GET` | `/api/meals/summary/?date=` | Daily totals: calories, macros, remaining kcal, top tags |
| `DELETE` | `/api/meals/{id}/` | Delete a meal |
| `GET` | `/api/meals/trends/?days=7` | Per-day calorie/meal totals for the last N days (max 30), gap-filled |

### Example: create a meal
```bash
curl -X POST http://localhost:8000/api/meals/ \
  -H "Content-Type: application/json" \
  -d '{"name":"Dal Makhani","calories":280,"protein_g":11,"carbs_g":30,"fat_g":12,"tags":["vegetarian"],"eaten_at":"2026-07-16T13:00:00Z"}'
```

### Validation rules
- `calories`: 1–5000
- `name`: max 100 characters
- `tags`: must be from `vegetarian, non-vegetarian, vegan, high-protein, low-carb, snack`
- `eaten_at`: cannot be in the future
- Invalid input returns `400` with the specific field and reason, e.g. `{"calories": "calories must be between 1 and 5000."}`
- Creating a meal with the same name (case/whitespace-insensitive) within ±30 minutes of an existing entry returns `409 Conflict` — prevents accidental double-submits

---

## Data Model

`Meal`: `name`, `calories`, `protein_g`, `carbs_g`, `fat_g`, `tags` (array), `eaten_at`, `source` (`manual`/`ai`).

**Indexes**
- B-tree index on `eaten_at` — every endpoint filters or groups by date; this is the hottest column in the schema.
- GIN index on `tags` — tag filtering needs array-containment lookups, which only a GIN index makes fast on Postgres.

---

## How Summary and Trends Stay Fast

**`/summary/`** — one `.aggregate()` call computes total calories, macros, and meal count in a single DB round trip; nothing is fetched and summed in Python.

**`/trends/`** — the hard requirement is "gap-filled series, max 2 queries regardless of N days." This endpoint uses exactly **1**:
```python
Meal.objects.filter(eaten_at__date__gte=start, eaten_at__date__lte=today) \
    .annotate(day=TruncDate("eaten_at")) \
    .values("day") \
    .annotate(calories=Sum("calories"), meal_count=Count("id"))
```
Days with no meals don't come back from this query — so the code builds the full expected date range in Python and fills in zeros for any day missing from the query result. Zero extra DB round trips no matter how many days are requested.

---

## Logging

Every request logs one line to console: `METHOD PATH STATUS DURATIONms`, via custom middleware in `meals/middleware.py`.

---

## What's Not Included

- The optional AI Quick-Add endpoint (bonus) was skipped to keep focus on the required core.
- Runs on Django's dev server inside Docker rather than gunicorn — fine for this assessment's scope, would swap before real production use.