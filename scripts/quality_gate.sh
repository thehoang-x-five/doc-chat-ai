#!/usr/bin/env sh
set -eu

cd "$(dirname "$0")/.."
python -m ruff check server --exclude server/evaluation/datasets/raw
docker compose run --rm --no-deps backend sh -c \
  "python -m pip install --no-cache-dir -r requirements-test.txt && pytest -q tests"
docker compose exec -T backend alembic check
for step in test typecheck lint test:parity build; do
  npm --prefix fe run "$step"
done
