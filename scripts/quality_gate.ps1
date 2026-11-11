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

    foreach ($step in @('test', 'typecheck', 'lint', 'test:parity', 'build')) {
        npm --prefix fe run $step
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    }
} finally {
    Pop-Location
}
