# Plate — Project Requirements
Fitshield Dietfood Pvt Ltd · Full-Stack Developer Assessment

## 1. What We're Building
A mini meal-tracking module: Django REST API + React dashboard + Docker + live deployment.

## 2. Fixed Decisions (do not change)
| Item | Value |
|---|---|
| Data model | `Meal`: name, calories, protein_g, carbs_g, fat_g, tags, eaten_at |
| Seed data | `seed_meals.json` (50 meals), loaded on startup |
| Daily goal | 2000 kcal, from env var `DAILY_GOAL_KCAL`, never hardcoded |
| Allowed tags | vegetarian, non-vegetarian, vegan, high-protein, low-carb, snack |

## 3. Endpoints

### 1. `POST /api/meals/`
Create a meal entry.
```json
{
  "name": "Paneer Tikka",
  "calories": 320,
  "protein_g": 24, "carbs_g": 12, "fat_g": 18,
  "tags": ["vegetarian", "high-protein"],
  "eaten_at": "2026-06-12T13:30:00Z"
}
```
- 201 on success
- 409 if duplicate (same normalized name ± 30 min of `eaten_at`)
- 400 with per-field errors on invalid input

### 2. `GET /api/meals/?date=&tag=&search=&page=`
- Filters combinable (date + tag + search together)
- `page_size=10`, response includes `count` and `next`

### 3. `GET /api/meals/summary/?date=YYYY-MM-DD`
```json
{
  "date": "2026-06-12",
  "total_calories": 1540,
  "goal_kcal": 2000,
  "remaining_kcal": 460,
  "macros": { "protein_g": 92, "carbs_g": 160, "fat_g": 54 },
  "meal_count": 4,
  "top_tags": ["vegetarian", "high-protein"]
}
```
Must be computed with **one aggregation query** — no fetch-all-and-loop.

### 4. `DELETE /api/meals/{id}/`
- 404 if the meal doesn't exist

### 5. `GET /api/meals/trends/?days=7`
```json
{
  "days": 7,
  "series": [
    { "date": "2026-06-06", "calories": 1820, "meal_count": 4 },
    { "date": "2026-06-07", "calories": 0, "meal_count": 0 }
  ],
  "avg_daily_kcal": 1320,
  "best_day": { "date": "2026-06-08", "calories": 2140 },
  "days_over_goal": 1
}
```
- `days` defaults to 7, max 30 — outside range returns 400
- Gap-filling mandatory (empty days show zeros)
- **Max 2 DB queries total**, regardless of N days
- `avg_daily_kcal` averages over all N days including empty ones (unless justified otherwise in README)

## 4. Other Backend Requirements
- 400 with per-field error messages on validation failure
- All timestamps stored/returned in UTC, ISO 8601
- All config (DB URL, goal, allowed origins) in `.env`, never hardcoded
- One log line per request: method, path, status, response time (ms)

## 5. Data & API Discipline Rules (mandatory, this is the core of the grade)
| # | Rule |
|---|---|
| 1 | Summary computed in DB with one aggregation query |
| 2 | List endpoint runs constant number of queries — no N+1 |
| 3 | Serializer validation: calories 1–5000, name ≤100 chars, tags from allowed set only, `eaten_at` not in future |
| 4 | 400 responses name the exact field and reason |
| 5 | Pagination enforced server-side |
| 6 | DB indexes on `eaten_at` and `tags`, justified in README |
| 7 | One structured log line per request |
| 8 | Duplicate guard: 409 if same normalized name (lowercase, trimmed, collapsed spaces) exists within ±30 min of `eaten_at` |
| 9 | Trends: gap-filled series, max 2 queries regardless of N |

## 6. Bonus (optional — core scores 100%, bonus can only add)
`POST /api/meals/quick-add/`
```json
{ "text": "2 rotis, a bowl of dal makhani and one lassi" }
```
- One LLM call parses free text into structured meal entries
- Prompt stored as module-level constant `QUICK_ADD_PROMPT`
- Prompt returns raw JSON only, schema inline, under 200 tokens
- Model: gpt-4o-mini / gemini-1.5-flash / Groq llama3 only, API key in `.env`
- Unparseable output → 422, no retry
- Created meals carry `"source": "ai"`; manual entries carry `"source": "manual"`
- **A broken bonus that breaks the core is worse than no bonus.**

## 7. Frontend (React, no CSS framework)
- Add-meal form with inline validation mirroring backend rules
- Meal list with filters: date picker, tag dropdown, search box (all combinable)
- Summary bar: calories vs goal progress bar, macro totals, meal count
- Delete button per meal — list AND summary bar update live, no page reload
- Loading state on every fetch, disabled buttons while requests in flight
- Error state on API failure, empty state on no results
- Trends panel: 7-day bar chart, hand-rolled SVG/divs (no chart library), bars over goal marked, clicking a bar filters the list to that day
- Must connect to the live backend, not mock data

## 8. DevOps
**Local**
- `Dockerfile` for Django backend
- `docker-compose.yml` — `docker compose up` runs everything, seed data loads automatically
- `.env.example` with all required keys, no values committed

**Deployed**
- Backend live on free tier (Render / Railway / Fly.io)
- Frontend live on free tier (Vercel / Netlify / Render static)
- Both publicly accessible at submission time
- CORS configured with explicit frontend domain, no wildcard

## 9. Evaluation Weights
| Area | Weight |
|---|---|
| Backend | 25% |
| Data Discipline | 20% |
| Frontend | 25% |
| DevOps | 20% |
| README | 10% |

## 10. README Must Include
- Local setup (`docker compose up`, zero extra steps)
- Live backend URL
- Live frontend URL
- Data model + indexes with one-sentence reasoning each
- Exact aggregation query/ORM expression behind `/summary/`
- Gap-filling approach for `/trends/` and why it stays at 2 queries
- AI tools used and for what, specifically
- `QUICK_ADD_PROMPT` in full + model choice, if bonus done
- Section: "What I didn't finish and why"
