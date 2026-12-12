$ErrorActionPreference = 'Stop'
$repositoryRoot = Split-Path -Parent $PSScriptRoot

Push-Location -LiteralPath $repositoryRoot
try {
    & uv run --frozen --package shelfpilot-api --extra dev python -m ruff check --select I --fix --config services/api/pyproject.toml services/api
    if ($LASTEXITCODE -ne 0) {
        throw 'Import formatting failed.'
    }

    & uv run --frozen --package shelfpilot-api --extra dev python -m ruff format --config services/api/pyproject.toml services/api
    if ($LASTEXITCODE -ne 0) {
        throw 'Python formatting failed.'
    }

    Write-Host 'Formatting complete. Run scripts/check.ps1 to verify lint, types and tests.'
}
finally {
    Pop-Location
}
