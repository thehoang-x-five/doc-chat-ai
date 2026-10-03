#!/usr/bin/env sh
set -eu

cd "$(dirname "$0")/.."
python -m ruff check server --exclude server/evaluation/datasets/raw
docker compose run --rm --no-deps backend sh -c \
  "python -m pip install --no-cache-dir -r requirements-test.txt && pytest -q tests"
docker compose exec -T backend alembic check
docker compose exec -T frontend npm run lint
docker compose exec -T frontend npm run build
