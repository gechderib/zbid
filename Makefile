.PHONY: up down logs backend-shell backend-test backend-lint frontend-test frontend-lint migrate revision

up:
	docker compose up --build

down:
	docker compose down

logs:
	docker compose logs -f

backend-shell:
	docker compose exec backend bash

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
