# Dishcovery

A restaurant recommender that learns what you like to eat. It finds nearby restaurants, ranks them by your preferences, then with a model trained only on your own Try/Pass choices, and keeps learning as you rate more.

**Live demo:** <https://dishcovery-7cky.onrender.com>

_It runs on free hosting that sleeps when idle, so the first page can take a minute to load._

## What it does

- **Personal model per user:** your ratings never affect anyone else's rankings.
- **Quick start for new users:** pick the cuisines and price range you like. After 20 ratings, your own model takes over.
- **Suggestions near you:** each search shows your top 5 matches plus 5 random picks, so it keeps discovering new tastes.
- **Keeps learning:** the model retrains after every 50 new ratings.
- **Works on phones:** every page fits a small screen.
- **Your stats:** see your favorite cuisines, how picky you are at each price, and fun facts such as your longest streak and your riskiest pick.

## How it works

```
Browser -> Flask -> Google Places API   (nearby restaurants)
             |
             +----> scikit-learn        (ranks them for you)
             |
             +----> PostgreSQL          (accounts, ratings, models)
```

For the full request flow, file map and database schema, see [ARCHITECTURE.md](ARCHITECTURE.md).

## Tech stack

| Layer | Tools |
|---|---|
| Backend | Python 3.12, Flask |
| Machine learning | scikit-learn (logistic regression) |
| Database | PostgreSQL |
| Frontend | Jinja2, HTML/CSS, JavaScript |
| External API | Google Places API (New) |
| Security | Flask-WTF (form protection), Flask-Limiter (rate limits) |
| Testing | pytest, GitHub Actions |
| Hosting | Render (app, gunicorn), Neon (database) |

## Results

On 648 ratings from one test user, the model reaches **73% cross-validated accuracy**, against 66.5% for always guessing "pass". [REPORT.md](REPORT.md) explains how this was measured.

## Run it locally

You need Python 3.12, PostgreSQL, and a Google API key with **Places API (New)** enabled. Google searches may be billable; each search in the app makes one. Commands are for Windows PowerShell.

**1. Get the code and install packages**

```powershell
git clone https://github.com/DoPe-EyeSZ/FOOD-REC.git
cd FOOD-REC
py -3.12 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

**2. Create a database** in `psql` or pgAdmin:

```sql
CREATE DATABASE food_rec;
```

**3. Create a `.env` file** in the project folder. [.env.example](.env.example) lists every setting; these are the ones you need:

```ini
SECRET_KEY=any-long-random-string
GOOGLE_API_KEY=your-key
POSTGRES_HOST=localhost
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your-password
POSTGRES_DB_PROD=food_rec
```

**4. Start the app**

```powershell
python run.py
```

Open <http://localhost:5000/signup>. Tables are created automatically when you sign up.

**5. Run the tests** (optional)

```powershell
python -m pip install pytest
python -m pytest -v
```

The tests use a temporary database and a fake Google, so they never touch your data or cost anything. The PostgreSQL user must be allowed to create databases.

**Not working?** If `/` loads but `/signup` fails, the app cannot reach PostgreSQL. Check that its service is running and that `.env` is correct.

## Project docs

- [ARCHITECTURE.md](ARCHITECTURE.md): how the system is built
- [REPORT.md](REPORT.md): results, post-mortem and project log
- [STATUS.md](STATUS.md): what is done and what is next
