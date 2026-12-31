# Status

**Updated:** 2026-12-31 | **Deadline:** 2027-01-03, before the ESP32 project starts on Jan 4

**Goal:** a reliable, live project where Ryan can justify every decision in an interview.
**Live site:** <https://dishcovery-7cky.onrender.com>
**Next:** check the live site on a phone, then the resume and LinkedIn.

## Pick up here

**Where things are (2026-12-31):** the project is nearly finished. The site is live at its new Dishcovery link for $0 a month, and all 81 tests pass. The new statistics wording and fun facts are in `dev`, on their way to `master`.

**Must do**
1. [ ] Ryan: merge `dev` into `master`, which puts the statistics changes on the live site
2. [ ] Ryan: check the live site on a phone: search, rate one place, and open the statistics page
3. [ ] Ryan: update the resume with Claude on the web, using `REPORT.md` and `README.md`
4. [ ] Ryan: add the live link to LinkedIn
5. [x] Claude: update `INTERVIEW.md` and the other docs (2026-12-31)

**Optional, in this order**
1. [ ] History charts on the statistics page, starting with Try rate by month. See the [plan](#decisions)
2. [ ] Back up the database with `pg_dump` and test restoring it
3. [ ] Docker: Ryan writes a `Dockerfile` and `docker-compose.yml`

**Later, when an interview is scheduled:** practice `INTERVIEW.md`. Say "quiz me on INTERVIEW.md"

**To run the app:** `python run.py`, then open <http://localhost:5000>
**To run the tests:** `python -m pytest -v` (PostgreSQL must be running; Windows starts it automatically)

## Done

- [x] Audited the codebase
- [x] Got PostgreSQL running again after the lock file corruption
- [x] Fixed the rejected Google Places request
- [x] Limited the dev server to this PC (`127.0.0.1`)
- [x] Corrected the model accuracy claim in the docs
- [x] Gave each doc one purpose
- [x] Decided against an AWS-heavy plan (see [Decisions](#decisions))
- [x] Fixed the reliability bugs (Phase 1)
- [x] Fixed the main security gaps (Phase 2)
- [x] Tests run on GitHub and must pass before merging
- [x] Improved cold start: preferences form, better cards, loading states and phone layout (Phase 3)
- [x] Deleted the merged branches
- [x] Put the site back online with Render and Neon (Phase 4)
- [x] Fixed the login limit on the live site, which counted proxies instead of visitors
- [x] Redesigned the front end and expanded the statistics page

## Priorities

1. Get the last changes live and check them on a phone
2. Update the resume, then put the live link on LinkedIn

**If time runs short:** skip everything optional.

**Out of scope:** a big rewrite or a full frontend redesign.

## How we work

1. Claude explains the problem and the fix.
2. Claude makes the backend and frontend changes in small pieces. Ryan can take over any step.
3. For Docker and CI, Ryan writes the key parts, and Claude coaches and reviews.
4. Ryan tries each change in the browser and explains it back: what was wrong, why this fix, and how it was tested.
5. Claude updates this file and the [resume log](REPORT.md#resume-log).
6. New branches start from `dev` and merge back through a pull request. Once `dev` works, it merges into `master`.

---

## Phase 1: Reliability (Dec 28-29)

Merged into `master` on 2026-12-28. What changed and why is in the [report](REPORT.md#reliability-fixes-phase-1-2026-12-28).

- [x] Add a timeout to the Google call
- [x] When Google fails, log the real error and show a helpful message
- [x] Handle areas with too few restaurants, in cold start and the summary
- [x] Handle a new user who picks the same answer every time, which broke training
- [x] Stop hiding database errors, so a failed action cannot look successful
- [x] Remove the data leak from the app's accuracy calculation
- [x] Ryan: try the app once with real Google searches
- [x] Ryan: explain the account deletion and too-few-restaurants fixes
- [x] Commit and merge the branch
- [x] Ryan: explain the timeout, training and data leak fixes

**Tests and GitHub Actions (merged 2026-12-29)**
- [x] Ryan: learn the basics of workflows, jobs, steps and triggers
- [x] Claude: a few tests with pytest, a fake Google response and a temporary database
- [x] Keep the manual database scripts out of the test run
- [x] Ryan: write `.github/workflows/ci.yml`, with coaching: check out the code, set up Python 3.12, install packages, start PostgreSQL, run the tests
- [x] Ryan: push, then break a test on purpose to see it fail
- [x] Ryan: make passing tests required before merging into `dev` or `master`

**Done when:** Ryan can explain each fix, and tests run on every pull request into `dev` or `master`.

## Phase 2: Security (Dec 30)

Merged into `master` on 2026-12-28. What changed and why is in the [report](REPORT.md#security-fixes-phase-2-2026-12-28).

- [x] Add form protection (CSRF)
- [x] Check inputs on the server, including location, distance and ratings
- [x] Stop trusting restaurant details sent by the browser
- [x] Set secure cookie options
- [x] Upgrade Flask, Werkzeug, requests, gunicorn and python-dotenv, then recheck the app
- [x] Ryan: install the new packages
- [x] Commit and merge the branch
- [x] Ryan: try the security tests in the browser
- [x] Ryan: explain each fix back

**Done when:** forged or invalid requests are rejected, and the app still works.

## Phase 3: Cold start (Dec 31)

Merged into `master` on 2026-12-29. What changed and why is in the [report](REPORT.md#cold-start-phase-3-2026-12-29).

New users fill in one short form instead of rating 30 restaurants, then go straight to nearby suggestions. Each step is built and tried on its own.

- [x] **Preferences form:** select the cuisines they like, a price range, and an optional vegetarian checkbox
    - [x] Save the answers in their own table, separate from restaurant ratings
    - [x] Hide Statistics and Fetch Suggestions, and block both pages, until the form is done
    - [x] Skip the form for users who already have a trained model
- [x] **Ranking:** order suggestions by the form answers until the model takes over
    - [x] Selected cuisines start high, and all others start in the middle
    - [x] The model takes over at 20 ratings, with at least 2 Try and 2 Pass
- [x] **Restaurant cards:** show the address, and change "vegan" to "vegetarian"
- [x] **Loading states** while the browser finds the location and while Google searches run
- [x] **Phone layout** for the form, search, rating and summary pages
- [x] **Fixes from Ryan's trial:** empty statistics page, account deletion limit, accidental logout, and the login form showing while logged in
- [x] Tests for each step. The loading states and phone layout were checked in a real browser instead

**Price ranges (approximate):** $ is under $10, $$ is $11-30, $$$ is $31-60, $$$$ is over $60. Google sends a category, not dollar amounts.

**Done when:** a new user can fill in the form and rate their first suggestions on a phone-sized screen.

## Phase 4: Back online (Jan 1-2)

The site went live on 2026-12-30. What changed and why is in the [report](REPORT.md#back-online-phase-4-2026-12-30).

- [x] Ryan: pick a host. Render for the app, Neon for the database
- [x] Ryan: cap Google searches at 30 a day
- [x] Add a `/healthz` page and `.env.example`
- [x] Update the old comment in `api/api_function.py` about three Google calls
- [x] Confirm debug is off on the live site
- [x] Make rate limits use real visitor IPs, and prove it on the live site
- [x] Test the app under gunicorn, on Linux and on every pull request
- [x] Run one worker with four threads
- [x] Deploy, and open the site on a phone over HTTPS
- [x] Ryan: set Render to deploy `master` only after the tests pass
- [x] Ryan: run a real search on a phone and rate a restaurant
- [ ] Optional: Ryan writes a `Dockerfile` and `docker-compose.yml`

**Done when:** signup and a search work on a phone using the public link.

## Front end changes (Dec 30)

Merged into `master` on 2026-12-30, and live at the new link since 2026-12-31.

- [x] **Look:** the name Dishcovery, a clean font, and forest green, sage, cream and terracotta colors
- [x] **Login page:** says what the app does, with a clear button to create an account
- [x] **Search page:** two columns on desktop, with the form first on phones
- [x] **Rating card:** progress, open or closed at the top, and separate boxes for rating, price and drive time
- [x] **Unknown hours:** the pages say "Hours unknown" instead of "Closed". The model's input did not change
- [x] **Summary page:** the predicted chance of a Try and the user's answer are at the top of each card
- [x] **Statistics page wording and fun facts** (merged into `dev` on 2026-12-31): clearer wording, all four prices always shown, longest streak and most reviewed place instead of signup choices, and Risk taker (the least reviewed Try) instead of Hidden gem
- [x] **Statistics page:** a cuisine chart with three views, a price chart, and fun facts. The math is in `app/user_stats.py`

**Done when:** the changes are on the live site and work on a phone.

## Phase 5: Wrap-up (Jan 3)

- [x] Put the live link in the README
- [x] Update the README, ARCHITECTURE and REPORT to match what was built
- [x] Collect the problems and interesting decisions from every phase into `INTERVIEW.md`. Git ignores it, so it is only on Ryan's PC
- [ ] Ryan: update the resume with Claude on the web
- [ ] Ryan: put the live link on LinkedIn
- [x] Make sure `INTERVIEW.md` is up to date (2026-12-31). Practicing it waits until an interview is scheduled
- [ ] Optional: back up the database with `pg_dump` and test restoring it (see [Decisions](#decisions))

---

## Decisions

**The database backup is optional (2026-12-30).**

- The live database only holds test accounts and ratings, and the app creates its own tables. Losing it would mean signing up again.
- Neon's free plan can go back about 6 hours.
- The ratings behind the accuracy results are kept separately, in `instance/test_data_backup.db`.

**Revisit if:** real people start using the site. Then schedule daily backups and test restoring them.

**History charts wait until the must-do list is finished (2026-12-31).**

- The x-axis is time. Ratings are grouped by month, or by week for newer users.
- A group needs at least 4 ratings to show a percentage or an average.
- No table changes are needed, because every rating has a timestamp. `cuisine_stats` cannot be used, because it only has totals.
- First chart: Try rate. Then favorite cuisines, drive time or price, and new cuisines.
- Not possible yet: how often the model was right, or how its accuracy changed. Neither is saved.

**A new Render service for the Dishcovery link (2026-12-31).**

- Renaming a Render service does not change its `onrender.com` link, so Ryan made a new service and suspended the old one.
- Accounts and ratings were not affected, because they are stored in Neon.

**Render for the app, Neon for PostgreSQL (2026-12-30).**

- Both are free. Render's own free database expires after 30 days, and Neon's does not.
- The app only needed a new `DATABASE_URL`, so no database code changed.
- The cost: Render's free app sleeps after 15 idle minutes, so the first visit is slow. Open the link a minute before a demo.
- Google searches are capped at 30 a day, which should stay inside Google's free monthly allowance.

**Revisit if:** the slow first visit becomes a problem, or the app outgrows the free limits.

**AWS is not part of the main plan (2026-12-28).** It would add complexity without solving a problem that needs it:

- A model and its scaler are about 1.4 KB, so PostgreSQL stores them well.
- Training takes about 20 ms, so it does not need a separate service.
- The local database is under 10 MB, with 2 users.
- Hosting is a real need, but a simpler host covers it.

**Revisit if:** Ryan chooses to focus on cloud, or the app outgrows a simple host.

**New users pick preferences instead of rating 30 restaurants (2026-12-29).**

- It is faster, and their first ratings are for restaurants near them.
- The form answers are not used as fake restaurant ratings, because the rating, drive time and price would have to be made up. They rank early suggestions and set each cuisine's starting value.
- Ranking points are a first guess: cuisine up to 3, price up to 2, vegetarian options 1.
- The form cannot be edited later.
- The first model trains at 20 ratings instead of 30.

## Backlog

- [ ] More statistics: new vs. familiar cuisines, and a food personality with a radar chart
- [ ] Save the model's predictions, so the statistics page can show how often it guessed right
- [ ] Let users edit their preferences later
- [ ] Decide whether to keep `render.yaml`. The live service was set up by hand, so it does not read the file
- [ ] Plan a scikit-learn upgrade, since saved models depend on its version
- [ ] Optional AWS exercise: scheduled `pg_dump` to a private S3 bucket, with upload-only access, 30-day cleanup and a tested restore
- [ ] Remove old SQLite data from the repo. The REPORT results were measured on `instance/test_data_backup.db`, so keep a private copy first
