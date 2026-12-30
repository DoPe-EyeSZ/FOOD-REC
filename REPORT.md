# Project Report

Results, the December 2026 post-mortem, reliability, security and cold start changes, automated tests, and a running log of resume material.

**Stack:** Python 3.12, Flask, scikit-learn, PostgreSQL, Google Places API (New), Jinja2/JavaScript, pytest, GitHub Actions, gunicorn. Previously hosted on Render. _Planned: a new host; Docker is optional._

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
  - Add a database health check (_planned, Phase 4_).

### 2. Google rejected every search

- **Symptom:** after signup, an error page and `'int' object is not subscriptable` in the terminal.
- **Root cause:** Google returned 400 because the request included `minRating` and `priceLevels`, which are not documented for Nearby Search. The app then treated the error code as a list of restaurants, hiding the real message.
- **How it was isolated:** the same request was sent without each field, then without both. Only removing both worked, returning 20 restaurants.
- **Fix:** removed both fields from `api/api_function.py`. No useful filtering was lost: the minimum rating was 0 and every price level was allowed.
- **Prevention:**
  - Send only documented fields.
  - Log Google's real error and show a helpful message (done, see [Phase 1](#1-google-timeout-and-error-message)).
  - Test the failure path with a fake Google response (_automated test planned_).

## Reliability fixes (Phase 1, 2026-12-28)

**In one sentence:** the app worked when everything went right, but crashed or gave a false result when Google, the database or a user's answers did something unusual.

Each bug was reproduced on the original code first, then the same check was run on the fixed code. The checks used a temporary database and a fake Google response. Most are now [automated tests](#automated-tests-2026-12-29).

_Phase 3 later replaced the 30-restaurant cold start and the random suggestions described here._

| Situation | Before | After |
|---|---|---|
| Google rejects a search | Moved on to a broken restaurant page | Clear message, real error in the log |
| Google never answers | Could wait forever | Gives up after a few seconds, clear message |
| 4 restaurants nearby | Summary crashed | Summary shows 4 |
| 0 restaurants nearby | Generic error page | "Try a larger distance" |
| 30 identical answers | Training crashed; user had to rate 30 more | User carries on with random suggestions |
| Database fails while deleting an account | "Account successfully deleted", but the account remained | Error page, nothing deleted |
| Accuracy calculation | 75.5% (inflated) | 72.7% (honest) |

### 1. Google timeout and error message

- **Problem:** the request had no time limit. When Google returned an error, `get_recs` returned the error *number* where the route expected a *list of restaurants*, so the app broke later with a confusing message.
- **Fix:** `use_api` allows 3 seconds to connect and 6 seconds for a response. `search_restaurants` turns every failure into one error type, `PlacesAPIError`. The route logs Google's own message and shows the user a simple one.
- **Why those numbers:** cold start makes three calls in a row, about 27 seconds at worst, and gunicorn stops a request after 30 by default.
- **Trade-off:** if one of the three cold start calls fails, the whole page fails and the user tries again. This is simple, but repeats the calls that worked.
- **Where:** `api/api_function.py`, `ML/reccomendation.py`

### 2. Too few restaurants

- **Problem:** the code assumed there were always enough results. Cold start always picked 10 per city, the summary always read 10 rows, and Google leaves out the results field completely when nothing matches.
- **Fix:** use however many restaurants exist. Places without a driving route are skipped, because the model needs a drive time.
- **Where:** `ML/reccomendation.py`, `api/api_function.py`, `app/routes/submission.py`

### 3. Training when every answer is the same

- **Problem:** a model learns the difference between Try and Pass, so it cannot train with only one of them. Even 29 Pass and 1 Try was unsafe: it could crash or save a meaningless accuracy.
- **Fix:** train only with at least 10 ratings, including 2 of each answer. Until then, the user gets random nearby suggestions and a message explaining why. The app tries again on each visit to the search page.
- **Why random suggestions:** asking for 30 more ratings costs three more Google calls and could repeat forever for someone who passes on everything.
- **Where:** `can_train` in `ML/ml_model.py`, `app/routes/submission.py`

### 4. Hidden database errors

- **Problem:** every database function caught its own errors, printed them and carried on. The route never knew anything had failed, so it could report success.
- **Fix, part 1:** database functions no longer catch errors. The error reaches the route, which logs it and shows an error page with a failure status code.
- **Fix, part 2:** related changes are now one **transaction**: they all save or none do. A rating writes to three tables, and deleting an account clears four. Before, a failure in the middle left half-finished data.
- **Also:** if saving a rating fails, the user stays on the same restaurant and can retry.
- **Rule to remember:** functions in `data/` never commit. The caller commits once everything has worked.
- **Where:** all of `data/`, `app/routes/submission.py`

### 5. Data leak in the accuracy calculation

- **Problem:** the model uses "how often you accept this cuisine" as an input. That share was calculated from *all* ratings, including the ones used to test the model, so the test contained hints about its own answers.
- **Fix:** in each test round, the cuisine shares, the scaling and the model are learned from the training ratings only.
- **Also changed:** the ratings are now shuffled before testing, because the score depended on storage order. The saved model now learns from all ratings instead of 80%, since testing is done separately.
- **What it does not change:** the leak made the *score* look better than it was. Accuracy scores already saved stay inflated until each user's model retrains.
- **Where:** `cross_validate` and `train_save_model` in `ML/ml_model.py`

### Likely interview questions

- **How did you find these?** By asking what happens when each dependency fails or returns less than expected, then making it happen on purpose.
- **Why not catch errors where they happen?** A database function cannot know what the user should see. The route can, so it decides.
- **What is a transaction?** A group of changes that all succeed or all get undone.
- **Why report a lower accuracy?** The higher one was measured with hints from the test data, so it would not hold up on new restaurants.
- **What did you do next?** Turned these checks into automated tests that run on GitHub.

## Security fixes (Phase 2, 2026-12-28)

**In one sentence:** the app trusted whatever the browser sent, so I made the server check who sent each request and whether the data makes sense.

Each attack was tried on the old code first, then on the new code, using a temporary database and a fake Google response. All Phase 1 checks were run again and still pass. The main ones are now [automated tests](#automated-tests-2026-12-29).

| Attack or mistake | Before | After |
|---|---|---|
| Another site submits our forms | A rating was saved and an account could be deleted* | Rejected, nothing saved |
| Editing a restaurant's name in the page | Renamed it for **every** user | Ignored |
| Searching 5,000 miles, or latitude "nan" | Sent to Google | Rejected before calling Google |
| Blank username or very short password | Account created | Clear message, no account |
| Login cookie over plain HTTP | Allowed | HTTPS only on the live site |
| Known vulnerabilities in our listed packages | 10 | 0 |

*Deleting also needed the user's password.

### 1. Form protection (CSRF)

- **Problem:** browsers can attach your login cookie to a request even when another website started it. The app could not tell that apart from a real click.
- **Fix:** every form now carries a secret token tied to the user's session. Another site cannot read it, so its requests are rejected. Flask-WTF handles this.
- **Where:** `app/__init__.py`, plus one hidden field in each form

### 2. Not trusting the browser

- **Problem:** the rating form sent every restaurant detail back in hidden fields, and the app saved them. Hidden does not mean protected: anyone can edit them. Restaurants are shared, so one user could change what everyone sees.
- **Fix:** the browser now sends only the restaurant's ID and the answer. The details come from the session cookie, which is **signed**, so any edit makes it invalid.
- **Also:** search location, distance (1 to 30 miles), answers and signup details are checked on the server. The limits in the page are only for convenience.
- **Two bugs this fixed:** refreshing the summary no longer saves the last rating twice, and refreshing the first restaurant no longer loses its price.
- **Where:** `process_response`, `read_search_form` and `signup_problem` in `app/routes/submission.py`

### 3. Safer login cookie

- **`Secure`:** only sent over HTTPS. `run.py` turns this off because local development uses HTTP.
- **`HttpOnly`:** scripts on the page cannot read it.
- **`SameSite=Lax`:** not sent when another site posts a form to us. This backs up the form token.
- **Also:** logging in clears anything left from a previous user.
- **Where:** `app/__init__.py`, `run.py`

### 4. Package upgrades

- **Upgraded:** Flask, Werkzeug, requests, gunicorn and python-dotenv. The last one was found by a scan with `pip-audit`.
- **Not upgraded:** scikit-learn. Saved user models may not load correctly in a different version, so that needs its own plan.

### Likely interview questions

- **What is CSRF?** Another site using your logged-in browser to send requests you did not intend.
- **Why check on the server if the page already checks?** Anyone can skip the page and send a request directly.
- **What does a signed cookie do?** The user can read it but cannot change it without the server noticing.
- **What was the worst problem?** One user could change shared restaurant data for everyone.

## Automated tests (2026-12-29)

**In one sentence:** every change is tested on GitHub before it can be merged, so an old bug cannot quietly come back.

- **What:** 58 tests covering Google failures, accounts, security, the preferences form, ranking and training.
- **Safe to run:** they use a temporary database and a fake Google, so they never touch real data or cost money.
- **On GitHub:** each run starts a fresh machine with its own PostgreSQL and takes about a minute. `dev` and `master` only accept pull requests with passing tests.
- **Do the tests catch bugs?** Checked by breaking the code on purpose in a scratch copy: 11 breaks for the first tests and 11 for the preferences form. Every one was caught.
- **Where:** `tests/`, `.github/workflows/ci.yml`

### Likely interview questions

- **Why use a fake Google?** Real calls cost money, need internet and return different results each time. A fake can also fail on purpose.
- **Why test before merging instead of after?** If a test fails, the shared branch is still working.
- **Why was the pull request check shown twice?** Merging into `dev` counts as a push, so the push and pull request triggers both ran.

## Cold start (Phase 3, 2026-12-29)

**In one sentence:** new users used to rate 30 restaurants in fixed cities before getting anything useful; now they fill in one form and go straight to restaurants near them.

| | Before | After |
|---|---|---|
| First step | Rate up to 30 restaurants in California and New York | One form: cuisines, price range, vegetarian option |
| Google calls before the first useful search | 3 | 0 |
| Suggestions before there is a model | Random | Ranked by the form |
| First model | After 30 ratings | After 20 ratings |

### 1. How the form helps the model

- **Problem:** the model learns from choices about real restaurants. "I like Thai" has no rating, price or drive time, so saving it as a rating would mean making those up.
- **Fix:** the model already uses how often a user says Try to each cuisine. A selected cuisine starts with 2 pretend Try ratings, and any other with 1 Try and 1 Pass. Real ratings are added on top and outweigh them over time.
- **Why a separate table:** `cuisine_stats` holds what really happened, and the statistics page reads it. The pretend ratings only exist during the calculation. The form also has price and vegetarian answers, which `cuisine_stats` has no columns for.
- **Not measured yet:** no real user has gone from the form to a trained model, so there is no accuracy result for this change.
- **Where:** `data/preference_data.py`, `try_rate` in `api/api_function.py`, `ML/reccomendation.py`

### 2. Clearer pages

- **Cards** show the address, so two places with the same name can be told apart. "Vegan" became "vegetarian", which is what Google reports, and `$` now means the cheapest level everywhere.
- **Loading states** on the location and search buttons show that the app is working and block double clicks. In a browser check, three clicks sent one search.
- **Phones:** on a 360px screen, most logged-in pages scrolled sideways and Delete Account was cut off. All nine main pages now fit at 320, 360 and 430px, and the desktop pages did not change.

### 3. Found while trying it

- **One wrong password used up the account deletion limit**, because opening the page counted too. Now only password attempts count.
- **Loading the `/logout` address logged the user out.** Now only the Logout button does.
- **An empty statistics page was blank**, and the home page showed the login form to logged-in users. Both are fixed.

### Likely interview questions

- **What is the cold start problem?** A new user has no ratings, so the model has nothing to learn from.
- **Why still show random restaurants?** The model needs Pass examples too, and new places are how it finds new tastes.
- **Why not train on the form answers directly?** Most of the inputs would be made up, and the model would learn from them.

## In my own words (2026-12-28)

My understanding of the main fixes, from explaining them back. Reread this first before an interview.

- **Account deletion:** when a delete failed, the app printed the error in the terminal and carried on, so the site said "Account successfully deleted" while the account was still there. Now an error stops everything and nothing is half-deleted.
- **Too few restaurants:** the app expected at least 10 restaurants and crashed with fewer. Now it uses 10, or however many there are.
- **Timeout:** the app kept waiting for Google to respond, with no limit. Now it gives up after a few seconds and tells the user to try again.
- **Training crash:** a model cannot learn from only one kind of answer. It needs at least 10 ratings, with at least 2 Try and 2 Pass. Until then, suggestions follow the preferences form (they were random before Phase 3).
- **Security:** users can always change what their browser sends. I cannot stop that, but I control what the server accepts and saves.

- **Why preferences have their own table (2026-12-29):** saving 2 extra Try ratings in `cuisine_stats` would make a user's statistics wrong, because those only count restaurants they have really seen. We also store a price range and a vegetarian choice, which do not belong there.
- **How the summary shows an address that is not in the database (2026-12-29):** it is in the session cookie with the rest of the suggestions. The browser sends the cookie back with every request.

### The data leak, step by step

The model could not see the hidden test ratings, but it could see each cuisine's acceptance rate, which included them. It then used that rate while being tested on those same ratings.

Example: I rated three Thai restaurants Pass, Pass and Try, and the Try is hidden for the test.

| | Thai acceptance rate given to the model | Hint? |
|---|---|---|
| Before | 1 of 3 = 33% | Yes, the 1 is the hidden answer |
| After | 0 of 2 = 0% | No |

- **Before:** calculate the rate, hide the test ratings, test.
- **Now:** hide the test ratings, calculate the rate from what is left, test.
- **How to spot one:** ask whether an input is calculated from the answers, and whether that happened before the split. Be suspicious of a surprisingly good score.
- **How it was found:** an AI-assisted code review pointed it out. Measuring again without the leak confirmed it: 75.5% became about 73%.

## Model results

Measured on the 648 ratings in `instance/test_data_backup.db`, all from one test user.

| Measure | Result |
|---|---|
| Always guessing "pass" | 66.5% |
| Accuracy with the old, leaky calculation | 75.5% |
| **Accuracy without data leakage** | **about 73%** |
| **ROC AUC without data leakage** | **0.75** |

**Why "about":** the score moves with how the ratings are split. The app's fixed split gives 72.7%. Across 40 other random splits it averaged 73.4%, ranging from 72.4% to 75.0%.

**What the leak was:** the app calculated each cuisine's acceptance share from all ratings, including the ones being tested. It was [fixed in Phase 1](#5-data-leak-in-the-accuracy-calculation). An earlier 77.4% figure, from 762 ratings, used the leaky method and could not be reproduced from the data in this repo.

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
- Replaced a 30-restaurant onboarding step with a one-page preferences form that ranks a new user's first suggestions and gives their model a starting point, cutting Google API calls before the first search from 3 to 0.

**Debugging**
- Restored a failed app by tracing two layered faults: a PostgreSQL lock file corrupted by an unclean shutdown, and an external API rejecting undocumented request fields.

**Reliability (Phase 1)**
- Made failures safe across the Google Places API and PostgreSQL by adding timeouts, clear error handling and all-or-nothing transactions, fixing a bug that reported a failed account deletion as successful.

**Security (Phase 2)**
- Closed a flaw that let any user alter shared restaurant data, added CSRF protection and server-side validation, and removed all 10 known vulnerabilities in the listed dependencies.

**Automated testing**
- Built a CI pipeline with GitHub Actions and PostgreSQL that runs 58 tests in about a minute and blocks merging when any fail, covering API failures, security, transactions and model training.

**Mobile layout (Phase 3)**
- Made all nine main pages fit phone screens and added loading feedback that prevents duplicate paid API calls.

### Waiting on work

**Hosting (Phase 4)**
- Deployed the app to [host] with HTTPS and a health check, running at $[X] a month.
- _Measure: monthly cost, typical and slowest response times._

**Docker (Phase 4, optional)**
- Containerized the app and PostgreSQL with Docker Compose, replacing [X] setup steps with one command.
- _Measure: image size, setup steps before and after._

### Entry template

```
**Topic (date)**
- Changed:
- Why it matters:
- Result (measured):
- Draft bullet:
```
