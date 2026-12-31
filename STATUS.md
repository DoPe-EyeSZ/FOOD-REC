# Status

**Updated:** 2026-12-31 | **Deadline:** 2027-01-03, before the ESP32 project starts on Jan 4

**Goal:** a reliable, live project where Ryan can justify every decision in an interview.
**Live site:** <https://dishcovery-7cky.onrender.com>
**Next:** check the new live site on a phone, then the rest of Phase 5.

## Pick up here

**Where things are (2026-12-31):** the site is live for $0 a month, about two days early. Signup, search and rating work on a phone, and all 81 tests pass. The front end changes are live, and the site has a new Dishcovery link. The old Render service is suspended. Phase 4 is finished except Docker, which is optional.

**Front end (merged into `master`)**
1. [x] Claude: look through every page on desktop and phone sizes, and suggest changes
2. [x] Ryan: pick the changes, the name (Dishcovery) and the colors
3. [x] Make the changes. See [what changed](#front-end-changes-dec-30)
4. [x] Ryan: merge into `dev`, then `master`, and move the site to a new Render service for the Dishcovery link
5. [ ] Ryan: check the new link on a phone, including a search and a rating

**Then finish [Phase 5](#phase-5-wrap-up-jan-3)**
6. [ ] Ryan: pick the strongest resume bullets
7. [ ] Ryan: add the live link to LinkedIn
8. [ ] Claude: make sure `INTERVIEW.md` is up to date (last updated 2026-12-30)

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

1. Check the new live site on a phone
2. Wrap up: resume bullets, then the live link on LinkedIn, then a last check of `INTERVIEW.md`

**If time runs short:** cut visual polish, Docker and the database backup.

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
- [ ] **Statistics page wording and fun facts** (on the `fun-facts` branch, not merged yet): clearer wording, all four prices always shown, longest streak and most reviewed place instead of signup choices, and Risk taker (the least reviewed Try) instead of Hidden gem
- [x] **Statistics page:** a cuisine chart with three views, a price chart, and fun facts. The math is in `app/user_stats.py`

**Done when:** the changes are on the live site and work on a phone.

## Phase 5: Wrap-up (Jan 3)

- [x] Put the live link in the README
- [x] Update the README, ARCHITECTURE and REPORT to match what was built
- [x] Collect the problems and interesting decisions from every phase into `INTERVIEW.md`. Git ignores it, so it is only on Ryan's PC
- [ ] Ryan: pick the strongest resume bullets
- [ ] Ryan: put the live link on LinkedIn
- [ ] Make sure `INTERVIEW.md` is up to date. Practicing it waits until an interview is scheduled
- [ ] Optional: back up the database with `pg_dump` and test restoring it (see [Decisions](#decisions))

---

## Decisions

**The database backup is optional (2026-12-30).**

- The live database only holds test accounts and ratings, and the app creates its own tables. Losing it would mean signing up again.
- Neon's free plan can go back about 6 hours.
- The ratings behind the accuracy results are kept separately, in `instance/test_data_backup.db`.

**Revisit if:** real people start using the site. Then schedule daily backups and test restoring them.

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

- [ ] Decide whether to add a chart of how a user's preferences change over time. Every rating already has a saved date, so the data should be there
- [ ] More statistics: new vs. familiar cuisines, and a food personality with a radar chart
- [ ] Save the model's predictions, so the statistics page can show how often it guessed right
- [ ] Let users edit their preferences later
- [ ] Decide whether to keep `render.yaml`. The live service was set up by hand, so it does not read the file
- [ ] Plan a scikit-learn upgrade, since saved models depend on its version
- [ ] Optional AWS exercise: scheduled `pg_dump` to a private S3 bucket, with upload-only access, 30-day cleanup and a tested restore
- [ ] Remove old SQLite data from the repo. The REPORT results were measured on `instance/test_data_backup.db`, so keep a private copy first
