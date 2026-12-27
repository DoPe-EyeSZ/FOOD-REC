# Project Summary: Personal Restaurant Recommender

A web app that learns each user's dining preferences. It finds nearby restaurants through Google Places, ranks them with a model trained only on that user's Try/Pass decisions, and retrains as they rate more.

**Stack:** Python 3.12, Flask, scikit-learn, PostgreSQL (psycopg2), Google Places API (New), Jinja2/JavaScript, gunicorn, Render

## Core functionality

- Accounts with hashed passwords and rate-limited routes
- One logistic regression model per user over 9 features, stored in PostgreSQL
- Cold-start flow: 30 ratings before the first model is trained
- 10 suggestions per search: the top 5 predictions plus 5 random picks for exploration
- Automatic retraining after 50 new interactions
- Personal statistics on cuisines seen and accepted

## Metrics

| Metric | Value | Source |
|---|---|---|
| CV accuracy, 762 interactions | 77.4% ± 4.0% | README; not reproduced, since that dataset is not in the repo |
| CV accuracy, 648 interactions | 75.5% ± 5.0% | Re-run with the repo's method on `instance/test_data_backup.db` |
| CV accuracy, leak-free | **73.1%** | Same data, cuisine ratios computed from training folds only |
| Always predicting "reject" | 66.5% | Same data |
| ROC AUC, leak-free | **0.75** | Same data |
| Unique restaurants | 399 | Same data |

**Be ready to explain the 77%.** The current method lets test rows influence the cuisine feature, and always guessing "reject" already scores 66.5%. On the 648-row data, the fair claim is about **73% against a 66.5% baseline**. All of this data comes from one test user.

### Measure once it is running

- Leak-free accuracy and AUC on the full 762 interactions
- Acceptance rate of the top 5 picks against the 5 random ones. The app already shows both, but you must start recording which is which
- p50/p95 latency for a recommendation, with and without the Google call
- Training time per user
- Google calls and cost per session
- Test coverage, image size and deploy time, after the Docker/AWS work

## Draft resume bullets

**Current (usable now)**

- Built a full-stack restaurant recommender with Flask, PostgreSQL and the Google Places API that trains a separate scikit-learn model for each user and retrains automatically after 50 new interactions.
- Engineered a 9-feature logistic regression pipeline with per-user cuisine encoding, reaching 73% leak-free cross-validated accuracy (0.75 AUC) against a 66.5% majority-class baseline on 648 labeled interactions.
- Solved cold start with a 30-restaurant onboarding flow, and balanced top-ranked picks with random exploration to keep collecting useful training data.

**Upcoming (fill in only after the work is done)**

- Containerized the app and PostgreSQL with Docker Compose, cutting local setup from [X] manual steps to one command and producing a [X] MB image.
- Deployed to AWS ([EC2 / ECS Fargate], ECR, [RDS]) with GitHub Actions CI/CD, reducing deploy time to [X] minutes at [X] ms p95 latency.
