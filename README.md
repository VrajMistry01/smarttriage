# SmartTriage

An NLP-based support ticket triage system. Given a customer ticket (text + optional images), it either suggests the resolution from a similar past ticket or creates a new ticket with the correct category for routing.

**Status:** In active development. MVP in progress.

## What it does

1. Accepts a text description (and optionally one or more attached images).
2. Runs OCR on the images to pull out any readable text (Tesseract).
3. Classifies the combined text into one of ~10 support categories.
4. Searches past tickets for the closest match using TF-IDF cosine similarity.
5. If similarity + confidence + category agree, returns the existing resolution.
6. Otherwise creates a new ticket with the predicted category.

The system is designed to **prefer creating a ticket over giving the wrong answer** — user trust over model confidence.

## Tech stack

- Python 3.11, scikit-learn, pandas, numpy
- Tesseract OCR via pytesseract
- Django + Django REST Framework
- Docker + Docker Compose for the dev environment

## Project documents

- [PROJECT_SCOPE.md](./PROJECT_SCOPE.md) — what's being built and why
- [DESIGN.md](./DESIGN.md) — engineering detail (decision policy, API contract, model card, decision log)

## Local development

This project runs inside a Docker container. With Docker Desktop installed:

```bash
docker compose build
docker compose up -d
docker exec -it smarttriage-dev bash
```

Inside the container:

```bash
python scripts/verify_env.py
```

You should see all checks pass before doing anything else.

## Progress

- [x] Phase 0: Project scope and design
- [x] Phase 1: Docker dev environment
- [ ] Phase 2: Git & GitHub setup
- [ ] Phase 3+: Dataset → cleaning → EDA → model → API → tests