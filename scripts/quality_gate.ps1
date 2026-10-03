$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $PSScriptRoot
Push-Location $repoRoot
try {
    python -m ruff check server --exclude server/evaluation/datasets/raw
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    docker compose run --rm --no-deps backend sh -c `
        "python -m pip install --no-cache-dir -r requirements-test.txt && pytest -q tests"
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    docker compose exec -T backend alembic check
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    docker compose exec -T frontend npm run lint
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    docker compose exec -T frontend npm run build
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
} finally {
    Pop-Location
}
