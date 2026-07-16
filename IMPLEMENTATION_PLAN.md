# Plate — Implementation Plan
2 hours total · Hour 1: Backend · Hour 2: Frontend + Deploy + Docs

## Current State (checked)
```
Fitshield/
├── config/          ✅ __init__, asgi, settings, urls, wsgi
├── meals/           ✅ __init__, admin, apps, models, tests, views
│   └── migrations/  ✅ __init__
└── manage.py        ✅
```
To remove: `config/__pycache__/` (add `__pycache__/` to `.gitignore`).

To add before coding starts:
```
Fitshield/
├── .env
├── .env.example
├── .gitignore
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── seed_meals.json
├── README.md
└── meals/
    ├── serializers.py
    ├── urls.py
    └── management/
        ├── __init__.py
        └── commands/
            ├── __init__.py
            └── seed_meals.py
```

---

## Phase 0 · Setup (0:00–0:10)

1. `python -m venv venv && source venv/bin/activate`
2. `pip install djangorestframework django-environ django-cors-headers psycopg2-binary`
3. `pip freeze > requirements.txt`
4. Create `.gitignore`:
   ```
   __pycache__/
   *.pyc
   .env
   db.sqlite3
   venv/
   ```
5. Create `.env` and `.env.example`:
   ```
   DEBUG=True
   SECRET_KEY=changeme
   DATABASE_URL=postgres://user:pass@localhost:5432/plate
   DAILY_GOAL_KCAL=2000
   ALLOWED_ORIGINS=http://localhost:5173
   ```
6. Wire `config/settings.py`:
   - `INSTALLED_APPS`: add `rest_framework`, `corsheaders`, `meals`
   - `MIDDLEWARE`: add `corsheaders.middleware.CorsMiddleware` (near the top)
   - `DATABASES` from `env.db()`
   - `CORS_ALLOWED_ORIGINS` from env, split on comma — no wildcard
   - `REST_FRAMEWORK` default pagination class + `PAGE_SIZE = 10`

**Decision to lock now:** Postgres, both locally (via Docker) and in prod — `ArrayField` + GIN index for `tags` only works on Postgres, and matching local/prod avoids migration surprises later.

---

## Phase 1 · Model + Indexes (0:10–0:20)

`meals/models.py`
- Fields: `name`, `calories`, `protein_g`, `carbs_g`, `fat_g`, `tags` (`ArrayField(CharField)`), `eaten_at`, `source` (default `"manual"`, for the bonus)
- `Meta.indexes`: index on `eaten_at`; GIN index on `tags`
- `python manage.py makemigrations meals && python manage.py migrate`
- Verify indexes actually exist (`\d meals_meal` in `psql`, or check the migration file)

---

## Phase 2 · Seed Loader (0:20–0:25)

`meals/management/commands/seed_meals.py`
- Reads `seed_meals.json`, bulk-creates `Meal` rows
- Idempotent: skip if `Meal.objects.exists()` — you'll rerun this often, don't let it create duplicates that trip your own 409 guard
- Test: `python manage.py seed_meals`

---

## Phase 3 · Serializer — validation + duplicate guard (0:25–0:40)

`meals/serializers.py`
- `calories`: 1–5000
- `name`: max 100 chars
- `tags`: subset of allowed set, reject anything else with the field name in the error
- `eaten_at`: reject if in the future
- `validate()`: normalize name (lower, strip, collapse whitespace), query for existing meal within ±30 min of `eaten_at` with the same normalized name → raise a custom exception that your view turns into 409 (DRF's default `ValidationError` returns 400, so handle this explicitly in the view or a custom exception handler)

Test immediately with curl — confirm 400 responses name the exact field, confirm submitting the same meal twice returns 409.

---

## Phase 4 · Views, easiest to hardest (0:40–0:55)

`meals/views.py` + `meals/urls.py` (include in `config/urls.py`)

1. **Create** — POST, use serializer, catch duplicate → 409
2. **Delete** — DELETE, `get_object_or_404` handles 404 automatically
3. **List** — GET with `Q` objects for date/tag/search, DRF pagination handles page/count/next
4. **Summary** — GET, single `.aggregate()` call with `Sum`/`Count`; top_tags from a `Counter` over the filtered queryset's tags (still one query — don't loop rows for the sum)
5. **Trends** — GET, the hard one:
   - Validate `days` (default 7, max 30, else 400)
   - Query 1: `.annotate(day=TruncDate('eaten_at')).values('day').annotate(calories=Sum('calories'), meal_count=Count('id'))` filtered to the date range
   - Build full date range in Python (`[start + timedelta(i) for i in range(days)]`), left-join against query results — gap-filling happens in memory, not in a second DB round trip per day
   - Compute `avg_daily_kcal`, `best_day`, `days_over_goal` from the filled series in Python

**Checkpoint:** curl all 5 endpoints. Confirm trends fires only 1 query — check with `django-debug-toolbar` or by printing `connection.queries`.

---

## Phase 5 · Logging middleware (0:55–1:00)

Simple custom middleware in `config/` or `meals/` logging `method, path, status, duration_ms` per request. Do this last so you're not debugging logging noise while debugging endpoint logic.

**→ End of Hour 1: all 5 endpoints live, returning real DB data, curl-tested.**

---

## Phase 6 · Frontend scaffold (1:00–1:15)

- `npm create vite@latest plate-frontend -- --template react`
- Components: `AddMealForm`, `Filters`, `MealList`, `SummaryBar`, `TrendsChart`
- Central state in the top-level `App` (useState/useReducer) — pass fetch functions down, don't let each component own its own copy of the meal list
- `.env` with `VITE_API_URL` pointing at your local backend for now

## Phase 7 · Wire up data flow (1:15–1:35)

- Fetch summary + list on load, on filter change, on add, on delete
- **After add/delete: refetch or optimistically update both list and summary in the same state update** — this is the first thing evaluators check
- Inline validation mirroring backend rules before submit
- Loading/disabled states, error banner, empty state

## Phase 8 · Trends chart (1:35–1:45)

- Hand-rolled SVG or divs, bar height proportional to calories, bars over `DAILY_GOAL_KCAL` get a distinct style
- Click handler on each bar sets the date filter state → triggers list refetch

## Phase 9 · Docker (1:45–1:55)

- `Dockerfile`: Python base image, install requirements, run migrations + seed + gunicorn on container start
- `docker-compose.yml`: `backend` + `db` (Postgres) services, seed runs automatically via entrypoint script — this must work with zero manual steps
- Test: `docker compose up` from a clean state

## Phase 10 · Deploy (1:55–2:05, slight overflow expected)

- Backend → Render/Railway/Fly, DB → Neon/Supabase, set env vars
- Frontend → Vercel/Netlify, `VITE_API_URL` pointing at deployed backend
- Update `CORS_ALLOWED_ORIGINS` on backend to the real frontend domain
- Smoke test the live curl example from the spec

## Phase 11 · README (last 5–10 min, don't skip)

Fill in every section from `PROJECT_REQUIREMENTS.md` §10. The "what I didn't finish and why" section is explicitly graded — be honest, not defensive.

---

## Cut List (if time runs short, in this order)
1. Bonus quick-add endpoint — skip entirely first
2. Trends click-to-filter interactivity — keep the chart, drop the click handler
3. Inline frontend validation polish — keep functional, skip niceties
4. Never cut: duplicate guard, per-field 400s, trends 2-query cap, live summary sync — these are the explicitly-graded discipline signals
