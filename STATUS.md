# Status

**Updated:** 2026-12-28 | **Deadline:** 2027-01-03, before the ESP32 project starts on Jan 4

**Goal:** a reliable, live project where Ryan can justify every decision in an interview.
**Next:** GitHub Actions, then Phase 3. Phases 1 and 2 are merged into `master`.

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

## Priorities

1. Run tests on every push with GitHub Actions
2. Improve cold start
3. Put the site back online

**If time runs short:** cut visual polish first, then Docker.

**Out of scope:** a big rewrite or a full frontend redesign.

## How we work

1. Claude explains the problem and the fix.
2. Claude makes the backend and frontend changes in small pieces. Ryan can take over any step.
3. For Docker and CI, Ryan writes the key parts, and Claude coaches and reviews.
4. Ryan explains each change back: what was wrong, why this fix, and how it was tested.
5. Claude updates this file and the [resume log](REPORT.md#resume-log).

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
- [ ] Ryan: explain the timeout, training and data leak fixes

**Tests and GitHub Actions (next)**
- [ ] Ryan: learn the basics of workflows, jobs, steps and triggers
- [ ] Claude: a few tests with pytest, a fake Google response and a temporary database
- [ ] Keep the manual database scripts out of the test run
- [ ] Ryan: write `.github/workflows/tests.yml`, with coaching: check out the code, set up Python 3.12, install packages, start PostgreSQL, run the tests
- [ ] Ryan: push, then break a test on purpose to see it fail
- [ ] Ryan: make passing tests required before merging into `master`

**Done when:** Ryan can explain each fix, and tests run on every push.

## Phase 2: Security (Dec 30)

Merged into `master` on 2026-12-28. What changed and why is in the [report](REPORT.md#security-fixes-phase-2-2026-12-28).

- [x] Add form protection (CSRF)
- [x] Check inputs on the server, including location, distance and ratings
- [x] Stop trusting restaurant details sent by the browser
- [x] Set secure cookie options
- [x] Upgrade Flask, Werkzeug, requests, gunicorn and python-dotenv, then recheck the app
- [x] Ryan: install the new packages
- [x] Commit and merge the branch
- [ ] Ryan: try the security tests in the browser
- [ ] Ryan: explain each fix back

**Done when:** forged or invalid requests are rejected, and the app still works.

## Phase 3: Cold start (Dec 31)

- [ ] Loading state while Google searches run
- [ ] "7 of 30" progress
- [ ] Restaurant cards that work on phones

**Done when:** a new user can finish all 30 ratings on a phone-sized screen.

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

## Backlog

- [ ] Logging out uses a plain link, so another site could log a user out (low risk)
- [ ] Plan a scikit-learn upgrade, since saved models depend on its version
- [ ] Optional AWS exercise: scheduled `pg_dump` to a private S3 bucket, with upload-only access, 30-day cleanup and a tested restore
- [ ] Automatic deployment after tests pass
- [ ] Remove old SQLite data from the repo. The REPORT results were measured on `instance/test_data_backup.db`, so keep a private copy first
