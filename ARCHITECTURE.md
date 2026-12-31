# Architecture

How the app works today. Setup is in [README.md](README.md); planned work is in [STATUS.md](STATUS.md).

## Overview

One Flask app renders the pages, calls Google, runs the model and talks to PostgreSQL through psycopg2 (raw SQL, no ORM).

```
Browser (Jinja2 pages, location JS)
   |  form POST: lat, lng, max_distance
   v
app/routes/submission.py ----> data/*.py ----> PostgreSQL
   |                              ^
   v                              |  cuisine stats, training rows
ML/*.py --------------------------+
   |
   v
api/api_function.py ----> Google Places API (New), Nearby Search
```

## Main flows

### Getting suggestions

1. `submission.html` reads the browser location and posts it with a maximum distance to `/user_submission`.
2. The route loads the user's saved model and scaler from `user_models`.
3. Google returns up to 20 nearby places, which are flattened into dicts. Places without a driving route are skipped. The address is only shown on the page, so it stays in the session and is not saved in the database.
4. Each cuisine is replaced by the user's Try rate for it, which starts from the setup form (see [New users](#new-users-cold-start)).
5. The model scores each place on nine features: dine-in, takeout, vegetarian, price, cuisine share, rating, rating count, open now and drive time.
6. The top 5 plus up to 5 random others are shuffled and kept in the signed session cookie. With no model yet, places are ranked by the setup form instead.
7. `/show_restaurant` shows one at a time. Each Try/Pass goes to `/process_response`. The browser sends only the place ID and the answer; the details saved come from the session.
8. After the last one, `summary.html` compares each choice with the model's prediction, if there was a model.

### New users (cold start)

1. After signup, `/preferences` asks for cuisines, a price range and an optional vegetarian preference. The answers are saved in `user_preferences`. Until then, the search and statistics pages redirect to the form and their menu links are hidden.
2. Suggestions are ranked by a score: cuisine Try rate (up to 3 points), price match (up to 2) and vegetarian options (1, if wanted). It is not a prediction, so the summary shows no percentage.
3. At 20 ratings, the first model is trained and takes over.

**Starting Try rate:** each cuisine starts with 2 pretend ratings: 2 Try if selected, otherwise 1 Try and 1 Pass. They are added during the calculation, in both training and suggestions, and never saved. Price and vegetarian answers are not given to the model.

Users who had a model before the form existed skip it, and their Try rates use real ratings only (0 if never seen).

### Training

- **When:** on `GET /user_submission`, at 20 ratings if there is no saved model, then after every 50 or more new ratings. The page waits for training to finish.
- **Needs:** at least 10 ratings, including 2 Try and 2 Pass. Otherwise training is skipped.
- **How:** `StandardScaler` + `LogisticRegression`. An 80/20 split and up to 5-fold cross-validation measure accuracy, then the saved model is trained on all ratings.
- **Where it is kept:** pickled into PostgreSQL, so models survive restarts and the app needs no local disk.

### Statistics

1. `/statistics` loads the user's ratings, oldest first, along with their cuisine totals and setup form answers.
2. `app/user_stats.py` turns them into the charts and fun facts. Nothing it calculates is saved.

`user_interactions` keeps one dated row per rating. `cuisine_stats` only keeps running totals, so anything about change over time has to use `user_interactions`.

### Security

- **Forms:** every form carries a CSRF token, checked by Flask-WTF.
- **Logout:** only the Logout button (a form post) logs out. Opening `/logout` does nothing.
- **Rate limits:** set per route by Flask-Limiter and kept in memory, so they reset on restart. Account deletion allows 5 password attempts an hour.
- **Input:** search, rating and signup values are checked on the server. Bad values get status 400.
- **Cookies:** `Secure`, `HttpOnly` and `SameSite=Lax`. `run.py` turns `Secure` off for local HTTP.

### When something fails

- **Location:** the browser gives up after 10 seconds, and the page says whether access was denied or the location was not found.
- **Google:** `search_restaurants` raises `PlacesAPIError` for a timeout, connection failure or rejected search. The user sees a "try again" message (status 502).
- **Database:** functions in `data/` do not catch errors or commit. The route logs the error and shows the error page (status 500).
- **Saving:** the caller commits once the whole action has worked, so a rating or an account deletion saves completely or not at all.

## Hosting

```
Visitor -> Render's proxies -> gunicorn (1 worker, 4 threads) -> Flask app -> Neon PostgreSQL
```

- **Deploying:** a merge into `master` runs the tests, and Render is set to deploy after they pass.
- **Rate limits** are counted in the worker's memory, so there must only be one worker. The visitor's IP is the third address from the right in `X-Forwarded-For` (`TRUSTED_PROXIES=3`). Recheck that number after changing hosts.
- **Health check:** Render opens `/healthz`, which has no rate limit and does not use the database.
- **Settings** are entered by hand in Render. The service does not read `render.yaml`, which describes the same setup for creating a new one.

## File map

| File | Responsibility |
|---|---|
| `run.py` | Starts the dev server; also the gunicorn target (`run:app`) |
| `config.py` | Reads the database settings |
| `app/__init__.py` | Creates the app: cookie settings, form protection and rate limiter |
| `app/routes/submission.py` | All routes: accounts, suggestions, ratings, stats |
| `app/user_stats.py` | The math behind the statistics page. Uses no database |
| `app/templates/`, `app/static/base.css` | Pages and styling |
| `ML/reccomendation.py` | Fetches, scores and picks restaurants |
| `ML/ml_model.py` | Trains, evaluates and saves a model |
| `api/api_function.py` | Google Places request, parsing, cuisine encoding |
| `data/data_functions.py` | Database connection and join queries |
| `data/*_data.py` | Table creation and queries, one file per table |
| `tests/`, `pytest.ini` | Automated tests, using a temporary database and a fake Google |
| `.github/workflows/ci.yml` | Runs the tests, then checks that gunicorn starts, on pull requests and pushes to `dev` and `master` |
| `render.yaml`, `Procfile`, `.python-version` | Hosting setup: start command and Python version |
| `.env.example` | Every setting the app reads, without real values |
| `model_testing/`, `test_postgres.py` | Manual scripts that use real databases; not automated tests |
| `instance/*.db` | Old SQLite data, not used by the app |

## Tests

`python -m pytest` creates a database called `food_rec_pytest`, runs the tests in `tests/` and deletes it. Google is always replaced by a fake, so no test makes a paid call.

GitHub Actions runs the same tests with its own PostgreSQL. `dev` and `master` only accept pull requests, and the tests must pass before merging.

The loading states and phone layout are not covered, because they need a real browser.

## Database schema

Tables are created on request with `CREATE TABLE IF NOT EXISTS`; there are no migrations.

| Table | Columns |
|---|---|
| `users` | **`user_id`**, `username` (unique), `password_hash` |
| `restaurants` | **`place_id`**, `dine_in`, `take_out`, `vegan_option`, `price_level`, `cuisine`, `name`, `created_at` |
| `user_interactions` | **`id`**, `user_id` → users, `place_id` → restaurants, `rating`, `rating_count`, `is_open`, `drive_time`, `accepted`, `timestamp` |
| `cuisine_stats` | **`user_id`** → users, **`cuisine`**, `shown`, `accepted` |
| `user_preferences` | **`user_id`** → users, `cuisines` (list), `price_level`, `vegetarian`, `created_at` |
| `user_models` | **`user_id`** → users, `model_data`, `scaler_data`, `cv_mean`, `interaction_count`, `trained_at` |

**Bold** = primary key; → = foreign key. Yes/no columns store 0 or 1, and `drive_time` is in seconds. `price_level` runs backwards: 5 = free, 1 = very expensive, 0 = unknown.

## Environment variables

Names are case-sensitive on Linux and in Docker, so use them exactly as shown.

| Variable | Needed | Purpose |
|---|---|---|
| `SECRET_KEY` | Always | Signs session cookies |
| `GOOGLE_API_KEY` | Always | Google Places API (New) |
| `POSTGRES_HOST`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | Without `DATABASE_URL` | Database connection (port is always 5432) |
| `POSTGRES_DB_PROD` | Without `DATABASE_URL` | The app's database, including when run locally |
| `POSTGRES_DB_TEST` | Manual scripts only | Database for the scripts in `model_testing/` |
| `DATABASE_URL` | Optional | Full connection string that replaces the `POSTGRES_*` values, unless it starts with `postgresql://localhost` |
| `TRUSTED_PROXIES` | Live site only | How many of the host's proxies visitors pass through. 3 on Render, unset locally |
| `PORT` | Optional | Web port; `run.py` defaults to 5000 |
