.PHONY: up down logs backend-shell backend-test backend-lint frontend-test frontend-lint migrate revision demo-data adminer

up:
	docker compose up --build

down:
	docker compose down

logs:
	docker compose logs -f

backend-shell:
	docker compose exec backend bash

# Runs against the live dev database — celery_worker/celery_beat are also operating on it in
# the background, which can race the auction-lifecycle integration tests (see README's
# "Backend tests" section for the disposable-database recipe this avoids that problem).
backend-test:
	docker compose exec backend pytest

backend-lint:
	docker compose exec backend sh -c "ruff check . && mypy app"

frontend-test:
	docker compose exec frontend npm test

frontend-lint:
	docker compose exec frontend npm run lint

migrate:
	docker compose exec backend alembic upgrade head

revision:
	docker compose exec backend alembic revision --autogenerate -m "$(m)"

demo-data:
	docker compose exec backend python -m app.db.seed_demo_data

adminer:
	docker compose --profile tools up -d adminer
