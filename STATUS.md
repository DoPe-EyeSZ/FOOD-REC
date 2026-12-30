# Status

**Updated:** 2026-12-29 | **Deadline:** 2027-01-03, before the ESP32 project starts on Jan 4

**Goal:** a reliable, live project where Ryan can justify every decision in an interview.
**Next:** try the phone layout, then merge `dev` into `master` and start Phase 4. The preferences form is merged into `dev`. Phases 1 and 2 and the automated tests are merged into `master`.

## Pick up here

**Where things are (2026-12-29):** the preferences form and the fixes from Ryan's trial are merged into `dev` (pull request #3), but not into `master` yet. So are the restaurant cards (#4) and loading states (#5). The phone layout is built on `phone-layout`, but **not committed yet**. All 58 tests pass.

1. [x] Ryan: merge pull request #3 into `dev`
2. [x] Restaurant cards: added the address, and changed "vegan" to "vegetarian", on the rating and summary pages
3. [x] Loading state: the search button shows "Finding restaurants…" and cannot be clicked twice
    - [x] Same for the location button, which also gives up after 10 seconds and explains what went wrong
4. [x] Phone layout: readable text, nothing cut off, and Try and Pass buttons that are easy to tap
    - [ ] Ryan: try it, then commit, push and open a pull request into `dev`
5. [ ] Merge `dev` into `master`, then start Phase 4
6. [ ] Ryan: delete the merged branches `add-tests`, `phase-1-reliability-fixes`, `phase-2-security`, `phase-3-cold-start`, `restaurant-cards` and `loading-state`

**What changed in the plan:**
- New users fill in a preferences form instead of rating 30 restaurants, so the "7 of 30" counter is no longer needed
- The first model trains at 20 ratings instead of 30
- The price labels were fixed with the form, so `$` means the same thing everywhere
- Logging out now needs the Logout button, which was a backlog item
- The UI makeover waits until the site is online

**Fixed after Ryan's trial:**
- Statistics shows "No data yet" instead of a blank page
- Only password attempts count toward the account deletion limit (5 per hour), not opening the page
- Opening or reloading `/logout` no longer logs anyone out
- The home page sends a logged-in user to the app instead of showing the login form

**To run the tests:** `python -m pytest -v`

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
- [x] Built the preferences form and connected it to ranking and training
- [x] Fixed the statistics, logout and account deletion issues from Ryan's trial

## Priorities

1. Improve cold start
2. Put the site back online

**If time runs short:** cut visual polish first, then Docker.

**Out of scope:** a big rewrite or a full frontend redesign.

## How we work

1. Claude explains the problem and the fix.
2. Claude makes the backend and frontend changes in small pieces. Ryan can take over any step.
3. For Docker and CI, Ryan writes the key parts, and Claude coaches and reviews.
4. Ryan explains each change back: what was wrong, why this fix, and how it was tested.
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

New users fill in one short form instead of rating 30 restaurants, then go straight to nearby suggestions. Each step is built and tried on its own.

- [x] **Preferences form:** select the cuisines they like, a price range, and an optional vegetarian checkbox
    - [x] Save the answers in their own table, separate from restaurant ratings
    - [x] Hide Statistics and Fetch Suggestions, and block both pages, until the form is done
    - [x] Skip the form for users who already have a trained model
- [x] **Ranking:** order suggestions by the form answers until the model takes over
    - [x] Selected cuisines start high, and all others start in the middle
    - [x] The model takes over at 20 ratings, with at least 2 Try and 2 Pass
- [x] **Restaurant cards:** show the address, and change "vegan" to "vegetarian" (price labels are done)
- [x] **Loading state** while Google searches run
- [x] **Phone layout** for the form, search, rating and summary pages
- [x] Tests for each step. The loading states and phone layout were checked in a real browser instead

**Price ranges (approximate):** $ is under $10, $$ is $11-30, $$$ is $31-60, $$$$ is over $60. Google sends a category, not dollar amounts.

**Done when:** a new user can fill in the form and rate their first suggestions on a phone-sized screen.

## Phase 4: Back online (Jan 1-2)

- [ ] Ryan: pick a simple host. Render's free tier works for a short demo, but its free database expires after 30 days
- [ ] Ryan: set a daily quota cap on the Google API
- [ ] Add a `/healthz` route and `.env.example`
- [ ] Confirm debug is off, and make rate limits use real visitor IPs
- [ ] Test the app under the upgraded gunicorn, which does not run on Windows
- [ ] Deploy, then test signup and a search on a phone over HTTPS
- [ ] Optional: Ryan writes a `Dockerfile` and `docker-compose.yml`

**Done when:** signup and a search work on a phone using the public link.

## Phase 5: Wrap-up (Jan 3)

- [ ] Back up the database with `pg_dump` and test restoring it
- [ ] Put the live link in the README and on LinkedIn
- [ ] Update the README, ARCHITECTURE and REPORT to match what was built
- [ ] Pick the strongest resume bullets and practice explaining them

---

## Decisions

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

## Backlog

- [ ] UI makeover, after the site is online
- [ ] Let users edit their preferences later
- [ ] Plan a scikit-learn upgrade, since saved models depend on its version
- [ ] Optional AWS exercise: scheduled `pg_dump` to a private S3 bucket, with upload-only access, 30-day cleanup and a tested restore
- [ ] Automatic deployment after tests pass
- [ ] Remove old SQLite data from the repo. The REPORT results were measured on `instance/test_data_backup.db`, so keep a private copy first
