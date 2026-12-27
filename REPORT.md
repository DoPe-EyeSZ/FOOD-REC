# Project Report

Results, the December 2026 post-mortem, and a running log of resume material.

**Stack:** Python 3.12, Flask, scikit-learn, PostgreSQL, Google Places API (New), Jinja2/JavaScript, gunicorn. Previously hosted on Render. _Planned: Docker, AWS, GitHub Actions._

## Post-mortem: app would not run locally (2026-12-27)

Two separate faults. The second was hidden until the first was fixed.

### 1. PostgreSQL would not start

- **Symptom:** the home page loaded, but `/signup` returned 500 with `Connection refused` on port 5432.
- **Root cause:** the PC restarted without a clean shutdown on 2026-09-14 while PostgreSQL was running. Its lock file, `postmaster.pid`, was left full of zero bytes. PostgreSQL could not read it and refused to start.
- **Fix:** confirmed no `postgres` process was running, backed up the data folder, renamed the lock file, and started the service from an administrator PowerShell.
- **Prevention:**
  - Shut Windows down normally, and check the PostgreSQL service first when the database is unreachable.
  - Keep regular `pg_dump` backups.
  - Never remove `postmaster.pid` while PostgreSQL is running.
  - Add a database health check to the Docker setup.

### 2. Google rejected every search

- **Symptom:** after signup, an error page and `'int' object is not subscriptable` in the terminal.
- **Root cause:** Google returned 400 because the request included `minRating` and `priceLevels`, which are not documented for Nearby Search. The app then treated the error code as a list of restaurants, hiding the real message.
- **How it was isolated:** the same request was sent without each field, then without both. Only removing both worked, returning 20 restaurants.
- **Fix:** removed both fields from `api/api_function.py`. No useful filtering was lost: the minimum rating was 0 and every price level was allowed.
- **Prevention:**
  - Send only documented fields.
  - Log Google's real error and show a helpful message (_planned, Phase 2_).
  - Test the failure path with a fake Google response (_planned, Phase 4_).

## Model results

Measured on the 648 ratings in `instance/test_data_backup.db`, all from one test user.

| Measure | Result |
|---|---|
| Always guessing "pass" | 66.5% |
| Accuracy as the app calculates it | 75.5% |
| **Accuracy without data leakage** | **73.1%** |
| **ROC AUC without data leakage** | **0.75** |

**What the leak is:** the app calculates each cuisine's acceptance share from all ratings, including the ones being tested. The honest number recalculates it from training data only. An earlier 77.4% figure, from 762 ratings, used the leaky method and could not be reproduced from the data in this repo.

## Resume log

Updated at the end of every phase. An entry is **Ready** only when the work is finished and I can explain it without notes.

### Ready once I can explain them

**Full-stack app**
- Built a restaurant recommender with Flask, PostgreSQL and the Google Places API, covering accounts, personalized rankings, rating history and usage statistics.

**Per-user machine learning**
- Designed a separate scikit-learn model for each user, stored in PostgreSQL so it survives restarts, with automatic retraining after every 50 new ratings.

**Honest evaluation**
- Found and corrected data leakage in model evaluation, reporting 73% cross-validated accuracy (0.75 AUC) against a 66.5% baseline on 648 ratings.

**Cold start and exploration**
- Solved the new-user problem with a 30-restaurant onboarding flow, and mixed top-ranked with random picks to keep collecting useful training data.

**Debugging**
- Restored a failed app by tracing two layered faults: a PostgreSQL lock file corrupted by an unclean shutdown, and an external API rejecting undocumented request fields.

### Waiting on work

**Docker (Phase 1)**
- Containerized the app and PostgreSQL with Docker Compose, replacing [X] setup steps with one command.
- _Measure: image size, setup steps before and after._

**Cold-start experience (Phase 2)**
- Redesigned onboarding with loading and progress feedback, [measured result].
- _Measure: loading time, share of new users who finish all 30 ratings._

**AWS (Phase 3)**
- Deployed the containers to AWS EC2 with HTTPS and least-privilege access, running at $[X] a month.
- _Measure: monthly cost, typical and slowest response times._

**CI/CD (Phase 4)**
- Automated testing, image builds and deployment with GitHub Actions and Amazon ECR, cutting release time from [X] to [X] minutes.
- _Measure: release time before and after, number of tests._

### Entry template

```
**Topic (date)**
- Changed:
- Why it matters:
- Result (measured):
- Draft bullet:
```
