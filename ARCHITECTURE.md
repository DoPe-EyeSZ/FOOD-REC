# Architecture & Technical Audit

Audited 2026-12-27 at commit `74f5fa0`. Items marked **(verified)** were run or measured. Everything else comes from reading the code.

**Why it fails locally (verified):** PostgreSQL is not running. A hard reboot on 2026-09-14 left its lock file, `postmaster.pid`, filled with NUL bytes, so the service exits with `FATAL: bogus data in lock file "postmaster.pid"`. Flask itself boots: `/` returns 200, and `/signup` returns 500 with `Connection refused` on port 5432. The fix is in [section 3](#3-how-to-run-locally-exact-sequence), step 1.

---

## 1. How It Works & Full Architecture

A server-rendered Flask monolith: one blueprint, raw SQL through psycopg2, and one scikit-learn model per user, stored in PostgreSQL.

```
Browser (Jinja2 pages, geolocation JS)
   |  form POST: lat, lng, max_distance
   v
app/routes/submission.py ----> data/*.py ----> PostgreSQL
   |                              ^
   v                              | cuisine stats, training rows, pickled model
ML/reccomendation.py -------------+
   |
   v
api/api_function.py ----> Google Places API (New), places:searchNearby
```

### Recommendation request

1. `submission.html` gets the browser location and posts `lat`, `lng` and `max_distance` to `/user_submission`.
2. The route loads the user's pickled model and scaler from `user_models`. There is no in-memory cache, although the README says there is.
3. `get_recs()` calls Google Places for up to 20 places and flattens each into a dict.
4. `cuisine` is replaced by the user's acceptance ratio for it (`accepted / shown`; unseen cuisines get 0).
5. The nine features are scaled and passed to `predict_proba`: dine-in, takeout, vegan, price, cuisine ratio, rating, rating count, open now, drive time.
6. The top 5 plus 5 random others are shuffled and stored in the session cookie.
7. `/show_restaurant` shows one at a time. Each Try/Pass posts to `/process_response`, which writes to `restaurants`, `user_interactions` and `cuisine_stats`.
8. After the last one, `summary.html` shows each decision beside its predicted probability.

### Cold start and retraining

- **Cold start:** with fewer than 10 interactions or no model, the user rates 30 restaurants: 10 from each of three hardcoded California/New York locations (3 Google calls). The first model is then trained.
- **Retraining:** runs inside `GET /user_submission` once there are 50 or more new interactions. That request waits for training to finish.
- **Training:** `StandardScaler` + `LogisticRegression(C=1.0)`, an 80/20 split and 5-fold CV. The saved model is the one fitted on the 80% split.

### File map

| File | Responsibility |
|---|---|
| `run.py` | Creates `app`; dev server entry point and gunicorn target (`run:app`) |
| `config.py` | Reads Postgres settings from the environment. Its `GOOGLE_API_KEY` and `FLASK_SECRET_KEY` are unused |
| `app/__init__.py` | App factory, session settings, rate limiter |
| `app/routes/submission.py` | Every route: auth, recommendations, responses, stats, account deletion |
| `ML/reccomendation.py` | Fetch, encode, score and select restaurants |
| `ML/ml_model.py` | Train, evaluate and save a user's model |
| `api/api_function.py` | Google Places client, response parsing, cuisine encoding |
| `data/data_functions.py` | DB connection and the two join queries |
| `data/{user,restaurant,interact,cuisine,user_model}_data.py` | `CREATE TABLE` and CRUD for one table each |
| `testing/collect_data.py`, `testing/train_model.py` | Interactive CLI scripts, not automated tests |
| `test_postgres.py` | Prints SQLite/Postgres row counts. Also creates a table in both databases |
| `instance/*.db` | Old SQLite data; the app does not use it |
| `Procfile` | `web: gunicorn run:app` (Render) |

---

## 2. Database Schema & Environment Variables

### Tables

There are no ORM models or migrations. Routes run `CREATE TABLE IF NOT EXISTS` on request.

| Table | Columns |
|---|---|
| `users` | `user_id` SERIAL PK, `username` TEXT UNIQUE NOT NULL, `password_hash` TEXT NOT NULL |
| `restaurants` | `place_id` TEXT PK, `dine_in`, `take_out`, `vegan_option` (0/1), `price_level` (0-5), `cuisine`, `name`, `created_at` |
| `user_interactions` | `id` SERIAL PK, `user_id` FK, `place_id` FK, `rating`, `rating_count`, `is_open` (0/1), `drive_time` (seconds), `accepted` (0/1), `timestamp` |
| `cuisine_stats` | PK (`user_id` FK, `cuisine`), `shown`, `accepted` |
| `user_models` | `user_id` PK/FK (cascade delete), `model_data` BYTEA, `scaler_data` BYTEA, `cv_mean`, `interaction_count`, `trained_at` |

- `price_level` is inverted: 5 = free, 1 = very expensive, 0 = unknown.
- `user_interactions.user_id` has no index, though most queries filter on it.

### Environment variables

| Variable | Required | Purpose |
|---|---|---|
| `SECRET_KEY` | Yes | Signs session cookies. The README wrongly calls it `FLASK_SECRET_KEY` |
| `GOOGLE_API_KEY` | Yes | Google Places API (New) |
| `POSTGRES_HOST` | Local | DB host. The port is not configurable (5432) |
| `POSTGRES_USER`, `POSTGRES_PASSWORD` | Local | DB login |
| `POSTGRES_DB_PROD` | Local | Database the web app uses, **even locally** |
| `POSTGRES_DB_TEST` | Scripts | Used by `collect_data.py` and `test_postgres.py` |
| `DATABASE_URL` | Hosted | Overrides all `POSTGRES_*` values unless it starts with exactly `postgresql://localhost` |
| `PORT` | No | Defaults to 5000 in `run.py` |

Your `.env` sets every locally required variable, but spells one `google_api_key`. That works on Windows, where names are case-insensitive **(verified)**, and **will fail on Linux/Docker**. Rename it to `GOOGLE_API_KEY`.

---

## 3. How to Run Locally (Exact Sequence)

PowerShell, from the repo root. Docker is not installed on this machine, so these steps use the installed PostgreSQL 18.

**1. Repair and start PostgreSQL** (PowerShell **as Administrator**)

```powershell
$data = "C:\Program Files\PostgreSQL\18\data"

# Must print nothing. If it lists a process, stop here: the server is running.
Get-Process postgres -ErrorAction SilentlyContinue

# Back up first: the crash may have damaged other files too.
Copy-Item $data "$HOME\pg18-data-backup" -Recurse

# Move the corrupt lock file aside, then start.
Rename-Item "$data\postmaster.pid" "postmaster.pid.corrupt"
Start-Service postgresql-x64-18
Get-Service postgresql-x64-18      # expect: Running
```

PostgreSQL should replay its write-ahead log on first start. If it still fails, read the newest file in `$data\log`.

**2. Check the login and databases** (normal PowerShell from here on)

```powershell
$psql = "C:\Program Files\PostgreSQL\18\bin\psql.exe"
& $psql -h localhost -U <POSTGRES_USER> -d postgres -l
```

Both database names from `.env` should be listed. Create any that are missing:

```powershell
& $psql -h localhost -U <POSTGRES_USER> -d postgres -c 'CREATE DATABASE <POSTGRES_DB_PROD>;'
```

**3. Create the environment and install**

```powershell
py -3.12 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If activation is blocked, run `Set-ExecutionPolicy -Scope Process RemoteSigned` first.

**4. Start the app**

An older `run.py` (PID 18200 at audit time) already holds port 5000. Stop it with Ctrl+C in its terminal, then:

```powershell
python run.py
```

**5. Verify, in this order**

1. `http://localhost:5000/` loads. This proves Flask only; it does not touch the database.
2. `http://localhost:5000/signup` loads. This proves the database connection.
3. Sign up. This creates tables, then calls Google three times, so it also proves the API key.

### What is failing?

| Symptom | Cause |
|---|---|
| `Connection refused` on 5432 | PostgreSQL is stopped; repeat step 1 |
| `password authentication failed` | Wrong `POSTGRES_USER` or `POSTGRES_PASSWORD`; see below |
| `database "..." does not exist` | Create it (step 2) |
| `The session is unavailable because no secret key was set` | `SECRET_KEY` is missing |
| "Oops! Something Went Wrong" after signup | Usually a Google error: key, billing or API not enabled. The terminal shows only an unhelpful `TypeError`, because `get_recs()` returns the status code as if it were results |
| "Too Many Requests" | `/user_submission` allows 20 requests an hour. Restarting resets the counter |

**Forgotten Postgres password:** in `$data\pg_hba.conf`, temporarily change the method on the `127.0.0.1/32` and `::1/128` lines to `trust`. Restart the service, run `ALTER USER <name> PASSWORD '<new>';` in psql, then **restore the original method and restart again**.

**README traps:** `.env.example`, `setup_database.py` and `app.py` do not exist, and Python 3.8 is too old for these pins (use 3.12).

---

## 4. Dependencies, Breakage & Vulnerabilities

### Packages

Checked against PyPI and OSV on 2026-12-27 **(verified)**. The pins are all installed on this machine's Python 3.12, so versions are not why the app fails.

| Package | Pinned | Latest | Action |
|---|---|---|---|
| gunicorn | 21.2.0 | 27.0.1 | **Upgrade first.** Request smuggling: CVE-2024-1135, CVE-2024-6827 (fixed in 22.0.0) |
| Werkzeug | 3.1.3 | 3.1.9 | Upgrade. Four `safe_join` CVEs involving Windows device names |
| requests | 2.32.3 | 2.34.2 | Upgrade. CVE-2024-47081, CVE-2026-25645 |
| Flask | 3.1.2 | 3.1.3 | Upgrade. CVE-2026-27205 (missing `Vary: Cookie`) |
| python-dotenv | 1.1.1 | 1.2.5 | Upgrade. CVE-2026-28684 affects `set_key`, which this app does not use |
| scikit-learn | 1.8.0 | 1.10.0 | Optional. Retrain afterwards: pickled models are not supported across versions |
| matplotlib | 3.10.8 | 3.11.2 | Move to dev requirements; only used for a local training plot |
| Flask-SQLAlchemy, Flask-Migrate | 3.1.1, 4.1.0 | same | Unused. Remove, or adopt them for migrations |
| psycopg2-binary, Flask-Limiter | 2.9.11, 4.1.1 | 2.9.13, same | No known vulnerabilities |

- Transitive packages are unpinned. The installed `urllib3` 2.3.0 and `Pillow` 11.1.0 have many advisories; a fresh venv should pick up newer versions.
- `requirements.txt` is UTF-16. pip reads it, but other tools may not. Convert it to UTF-8.

### Security

| Severity | Issue | Where |
|---|---|---|
| **High** | `debug=True` with `host="0.0.0.0"` exposes the Werkzeug debugger to your network; it can run code if its PIN is bypassed. Gunicorn deployments skip this block | `run.py:8` |
| **High** | A hardcoded password was removed in `be8daa6` but remains in the history of this **public** repo. It differs from your current Postgres password; change it anywhere else you used it | git history |
| **High** | No CSRF protection on any form, including account deletion | all templates |
| **Medium** | Restaurant data is saved from hidden form fields, so any user can alter the shared `restaurants` table | `submission.py:250-270` |
| **Medium** | No server-side checks on coordinates, distance, username or password length. The 30-mile cap is HTML only | `submission.py:91`, `:177` |
| **Medium** | Rate limits are per IP with no `ProxyFix`, so users behind a hosting proxy may share one limit. Counters are in memory, per worker, not in PostgreSQL as the README says | `app/__init__.py:8` |
| **Medium** | Models load with `pickle.loads`: anyone who can write to `user_models` can run code in the app | `user_model_data.py` |
| **Low** | `SESSION_COOKIE_SECURE` and `SAMESITE` are not set | `app/__init__.py` |
| **Low** | SQLite files holding your interaction history are committed publicly | `instance/` |

**No problem found:** SQL values are parameterized, passwords are hashed, and CORS is not enabled. The current `SECRET_KEY`, Google key and Postgres password do not appear in git history **(verified)**. Sessions are signed, not encrypted as the README says.

### Bugs to fix

1. **Google failures are hidden.** `get_recs()` returns an integer status code on error, but the caller checks for `None` (`reccomendation.py:69`, `submission.py:186`).
2. **Sparse areas crash.** Cold start needs at least 10 results per location (`reccomendation.py:65`), and the summary assumes exactly 10 (`submission.py:301`).
3. **One-sided ratings break training.** Accepting or rejecting everything leaves one class, which `LogisticRegression` cannot fit.
4. **Database errors are swallowed.** `data/*.py` prints and continues without rollback, so account deletion can report success after failing.
5. **Connections open outside `try`,** so a database outage gives a raw 500. After other errors, `signup()` returns nothing, which is also a 500.
6. **Rate-limit pages return 200** instead of 429 (`submission.py:417`).
7. **The Google call has no timeout** (`api_function.py:180`).
8. **Undocumented Google parameters.** `minRating` and `priceLevels` are not in the [Nearby Search reference](https://developers.google.com/maps/documentation/places/web-service/reference/rest/v1/places/searchNearby). I did not make a live (billable) call; if Google returns 400, remove these first.
9. **Reported accuracy is optimistic.** Cuisine ratios include the rows being tested. See `REPORT.md`.

---

## 5. Docker & AWS Readiness + Suggested Improvements

### Missing for Docker

- [ ] `Dockerfile`: `python:3.12-slim`, non-root user, gunicorn. gunicorn does not run on Windows, so this also gives you a production-like local server.
- [ ] Explicit bind: `gunicorn -b 0.0.0.0:8000 run:app`. Without `PORT` set, gunicorn listens on `127.0.0.1` and is unreachable from outside the container.
- [ ] `docker-compose.yml`: web + `postgres:18` with a volume and healthcheck. Set `POSTGRES_HOST=db`, not `localhost`.
- [ ] `.dockerignore`: `.env`, `.git`, `venv/`, `instance/`, `ML/models/`, `__pycache__/`.
- [ ] `GOOGLE_API_KEY` in uppercase, and a UTF-8 `requirements.txt`.
- [ ] `.env.example` containing names only.

Already in place: configuration comes from the environment, and models live in the database, so containers can be stateless.

### Recommended order

1. **Make it safe:** debug off by default, package upgrades, CSRF (Flask-WTF), input validation, bugs 1-5.
2. **Make it testable:** pytest with Google mocked. Rename `test_postgres.py`, which pytest would otherwise collect and run against your real databases.
3. **Containerize:** the checklist above, plus `/healthz` (process up) and `/readyz` (runs `SELECT 1`).
4. **Add migrations:** Alembic instead of `CREATE TABLE` inside requests, plus an index on `user_interactions(user_id)`.
5. **Add CI:** GitHub Actions running lint, tests, `pip-audit` and an image build.
6. **Deploy, then tune:** connection pooling, structured logs, background retraining, and Redis for rate limits if you run more than one worker.

Before caching Google results, check the Places terms: they restrict storing most content other than place IDs. That also applies to the names and ratings already being saved.

**Google cost:** every search bills at the Enterprise + Atmosphere tier because of the dine-in, takeout, vegetarian and routing fields. Dropping the unused `generativeSummary` will not lower the tier on its own. Set a quota and budget alert.

### AWS

**Recommended: one small EC2 instance running Docker Compose**, with images in ECR and secrets in SSM Parameter Store. It is the simplest option for a portfolio project and shows Docker, IAM and networking. Put HTTPS in front, because browsers require it for geolocation.

Move to **ECS Fargate + RDS PostgreSQL + a load balancer** if you want a more production-like setup; it costs noticeably more to leave running. Avoid Lambda here, since scikit-learn makes for a large package and slow cold starts.
