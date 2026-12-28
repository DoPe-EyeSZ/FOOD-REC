# Status

**Updated:** 2026-12-28 | **Deadline:** 2027-01-03, before the ESP32 project starts on Jan 4

**Goal:** a reliable, live project where Ryan can justify every decision in an interview.
**Next:** Ryan tries the Phase 1 fixes and explains them back, then Phase 2.

## Done

- [x] Audited the codebase
- [x] Got PostgreSQL running again after the lock file corruption
- [x] Fixed the rejected Google Places request
- [x] Limited the dev server to this PC (`127.0.0.1`)
- [x] Corrected the model accuracy claim in the docs
- [x] Gave each doc one purpose
- [x] Decided against an AWS-heavy plan (see [Decisions](#decisions))

## Priorities

1. Fix what can break or mislead
2. Close the main security gaps
3. Improve cold start
4. Put the site back online

**If time runs short:** cut visual polish first, then Docker. Do not go public without Phase 2.

**Out of scope:** a big rewrite or a full frontend redesign.

## How we work

1. Claude explains the problem and the fix.
2. Claude makes the backend and frontend changes in small pieces. Ryan can take over any step.
3. For Docker and CI, Ryan writes the key parts, and Claude coaches and reviews.
4. Ryan explains each change back: what was wrong, why this fix, and how it was tested.
5. Claude updates this file and the [resume log](REPORT.md#resume-log).

---

## Phase 1: Reliability (Dec 28-29)

Fixed on the `phase-1-reliability-fixes` branch. What changed and why is in the [report](REPORT.md#reliability-fixes-phase-1-2026-12-28).

- [x] Add a timeout to the Google call
- [x] When Google fails, log the real error and show a helpful message
- [x] Handle areas with too few restaurants, in cold start and the summary
- [x] Handle a new user who picks the same answer every time, which broke training
- [x] Stop hiding database errors, so a failed action cannot look successful
- [x] Remove the data leak from the app's accuracy calculation
- [ ] Ryan: try the app once with real Google searches
- [ ] Ryan: explain each fix back
- [ ] Commit and merge the branch

**On hold until Ryan has read up on them:**
- [ ] Automated tests for these fixes, using a fake Google response and skipping the manual database scripts
- [ ] Run the tests on every push with GitHub Actions

**Done when:** the fixes are merged and Ryan can explain each one.

## Phase 2: Security (Dec 30)

- [ ] Add form protection (CSRF)
- [ ] Check inputs on the server, including location, distance and ratings
- [ ] Set secure cookie options
- [ ] Upgrade Flask, Werkzeug, requests and gunicorn, then recheck the app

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

- [ ] Refreshing the first cold start page can show its price as "N/A" and save it as unknown
- [ ] Refreshing the summary page can save the last rating twice
- [ ] Optional AWS exercise: scheduled `pg_dump` to a private S3 bucket, with upload-only access, 30-day cleanup and a tested restore
- [ ] Automatic deployment after tests pass
- [ ] Remove old SQLite data from the repo. The REPORT results were measured on `instance/test_data_backup.db`, so keep a private copy first
