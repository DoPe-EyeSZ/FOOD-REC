# Status

**Updated:** 2026-12-27 | **Deadline:** 2027-01-03, before the ESP32 project starts on Jan 4

**Now:** waiting for this plan to be confirmed. No application code changes until then.
**Next:** Phase 1, Docker.

## Done

- [x] Audited the codebase
- [x] Got PostgreSQL running again after the lock file corruption
- [x] Fixed the rejected Google Places request
- [x] Limited the dev server to this PC (`127.0.0.1`)
- [x] Corrected the model accuracy claim
- [x] Gave each doc one purpose

## Priorities

1. Docker and a working live link
2. Cold-start polish
3. CI/CD
4. Security fixes: backlog, except the three needed before going public (Phase 3)

**If time runs short:** cut automatic deployment first, then extra polish.

## How we work

For Docker, AWS and CI/CD, Ryan builds and Claude coaches:

1. Claude explains the structure.
2. Ryan writes the key parts.
3. Claude reviews and helps debug.
4. Ryan explains it back.
5. Claude updates this file and the [resume log](REPORT.md#resume-log).

Claude handles repetitive boilerplate and the frontend polish, and takes over a step if asked.

---

## Phase 1: Docker (Dec 28-29)

```
docker compose up
  |-- web: gunicorn + Flask  <- built from Dockerfile
  |       | connects to host "db"
  |-- db:  PostgreSQL  ---->  volume (data survives restarts)
```

- **Image:** a packaged copy of the app and everything it needs. A **container** is a running image.
- **`Dockerfile`:** the recipe for the image. Packages are installed before code is copied, so code changes rebuild quickly.
- **`docker-compose.yml`:** starts both containers on a private network, where each reaches the other by name.
- **gunicorn:** the production web server, replacing Flask's debug server.

**Steps**
- [ ] Ryan: install Docker Desktop (needs WSL 2, probably a reboot)
- [ ] Claude: `.dockerignore`, `.env.example`, `/healthz` route
- [ ] Ryan: write the `Dockerfile`, then `docker-compose.yml`
- [ ] Ryan: create the AWS account by Dec 29, in case verification is slow

**Done when:** `docker compose up` starts everything, and an account survives a restart.

## Phase 2: Cold-start polish (Dec 30)

Claude does this directly, using the existing templates and CSS.

- [ ] Loading state while Google searches run
- [ ] "7 of 30" progress
- [ ] Cleaner restaurant cards that work on phones
- [ ] A helpful message when Google fails, with the real error logged

**Done when:** a new user can finish all 30 ratings on a phone-sized screen.

## Phase 3: AWS (Dec 31-Jan 1)

```
Phone/laptop --HTTPS--> free subdomain --> EC2 server
                                             |-- Caddy (HTTPS)
                                             |-- web
                                             |-- db + volume
```

- **EC2:** a rented server that runs the same Compose setup.
- **Security group:** its firewall; only web traffic is open to the public.
- **IAM:** controls who and what can use the AWS account.
- **Caddy:** provides HTTPS, which browsers require before sharing location.
- **Why not a managed database or load balancer?** They add cost this project does not need.

**Steps**
- [ ] Ryan: turn on MFA, and set an AWS billing alert and a Google daily quota cap
- [ ] Ryan: launch the server, set the firewall and install Docker, with coaching
- [ ] Ryan: point a free subdomain (such as DuckDNS) at it
- [ ] Before going public: upgrade gunicorn, confirm debug is off, make rate limits use real visitor IPs

**Cost:** new accounts get $100 in credit, up to $200, for up to 6 months or until it runs out. The live link costs money after that; the public IP alone is about $3.65 a month.

**Done when:** signup and a search work on a phone over HTTPS.

## Phase 4: CI/CD (Jan 2)

```
push to main -> tests -> build image -> store in ECR -> EC2 pulls and restarts
```

- **CI:** every push is tested automatically. **CD:** passing code goes live automatically.
- **ECR:** Amazon's storage for Docker images.
- **GitHub's AWS access:** a temporary login for each run, so no AWS keys are stored in GitHub.

**Steps**
- [ ] Rename the `master` branch to `main`
- [ ] Claude: a few tests with a fake Google response; keep the manual database scripts out of the test run
- [ ] Ryan: write the GitHub Actions workflow
- [ ] Ryan: connect GitHub to AWS, with coaching

**Done when:** a small text change goes live from a push alone.

## Phase 5: Wrap-up (Jan 3)

- [ ] Put the new link in the README and on LinkedIn
- [ ] Add the final diagram to the README and ARCHITECTURE
- [ ] Fill in measured results and pick the strongest resume bullets
- [ ] Set up and test a database backup

---

## Backlog

**Bugs**
- [ ] Areas with too few restaurants crash cold start or the summary
- [ ] Training fails if a new user picks the same answer every time
- [ ] Database errors are hidden, so a failed action can look successful
- [ ] The Google call has no timeout
- [ ] The app's accuracy calculation still has the data leak

**Security**
- [ ] Form protection (CSRF) and server-side input checks
- [ ] Upgrade Flask, Werkzeug and requests
- [ ] Secure cookie settings
- [ ] Remove old SQLite data from the repo
