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
3. Google returns up to 20 nearby places, which are flattened into dicts. Places without a driving route are skipped.
4. Each cuisine is replaced by the share of that cuisine the user has accepted (0 if never seen).
5. The model scores each place on nine features: dine-in, takeout, vegetarian, price, cuisine share, rating, rating count, open now and drive time.
6. The top 5 plus up to 5 random others are shuffled and kept in the signed session cookie. With no model yet, up to 10 random places are used.
7. `/show_restaurant` shows one at a time. Each Try/Pass goes to `/process_response`. The browser sends only the place ID and the answer; the details saved come from the session.
8. After the last one, `summary.html` compares each choice with the model's prediction.

### New users (cold start)

With fewer than 10 ratings, or fewer than 30 and no saved model, the user rates up to 30 restaurants: up to 10 from each of three fixed locations in California and New York. This makes three Google calls, one after another, then trains the first model.

### Training

- **When:** after cold start, then on `GET /user_submission` once there are 50 or more new ratings, or whenever there is no saved model. The page waits for training to finish.
- **Needs:** at least 10 ratings, including 2 Try and 2 Pass. Otherwise training is skipped.
- **How:** `StandardScaler` + `LogisticRegression`. An 80/20 split and up to 5-fold cross-validation measure accuracy, then the saved model is trained on all ratings.
- **Where it is kept:** pickled into PostgreSQL, so models survive restarts and the app needs no local disk.

### Security

- **Forms:** every form carries a CSRF token, checked by Flask-WTF.
- **Input:** search, rating and signup values are checked on the server. Bad values get status 400.
- **Cookies:** `Secure`, `HttpOnly` and `SameSite=Lax`. `run.py` turns `Secure` off for local HTTP.

### When something fails

- **Google:** `search_restaurants` raises `PlacesAPIError` for a timeout, connection failure or rejected search. The user sees a "try again" message (status 502).
- **Database:** functions in `data/` do not catch errors or commit. The route logs the error and shows the error page (status 500).
- **Saving:** the caller commits once the whole action has worked, so a rating or an account deletion saves completely or not at all.

## File map

| File | Responsibility |
|---|---|
| `run.py` | Starts the dev server; also the gunicorn target (`run:app`) |
| `config.py` | Reads the database settings |
| `app/__init__.py` | Creates the app: cookie settings, form protection and rate limiter |
| `app/routes/submission.py` | All routes: accounts, suggestions, ratings, stats |
| `app/templates/`, `app/static/base.css` | Pages and styling |
| `ML/reccomendation.py` | Fetches, scores and picks restaurants |
| `ML/ml_model.py` | Trains, evaluates and saves a model |
| `api/api_function.py` | Google Places request, parsing, cuisine encoding |
| `data/data_functions.py` | Database connection and join queries |
| `data/*_data.py` | Table creation and queries, one file per table |
| `testing/`, `test_postgres.py` | Manual scripts that use real databases; not automated tests |
| `instance/*.db` | Old SQLite data, not used by the app |

## Database schema

Tables are created on request with `CREATE TABLE IF NOT EXISTS`; there are no migrations.

| Table | Columns |
|---|---|
| `users` | **`user_id`**, `username` (unique), `password_hash` |
| `restaurants` | **`place_id`**, `dine_in`, `take_out`, `vegan_option`, `price_level`, `cuisine`, `name`, `created_at` |
| `user_interactions` | **`id`**, `user_id` → users, `place_id` → restaurants, `rating`, `rating_count`, `is_open`, `drive_time`, `accepted`, `timestamp` |
| `cuisine_stats` | **`user_id`** → users, **`cuisine`**, `shown`, `accepted` |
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
| `POSTGRES_DB_TEST` | Manual scripts only | Database for the scripts in `testing/` |
| `DATABASE_URL` | Optional | Full connection string that replaces the `POSTGRES_*` values, unless it starts with `postgresql://localhost` |
| `PORT` | Optional | Web port; `run.py` defaults to 5000 |
