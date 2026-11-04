$ErrorActionPreference = 'Stop'
$repositoryRoot = Split-Path -Parent $PSScriptRoot

Push-Location -LiteralPath $repositoryRoot
try {
    if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
        throw 'uv 0.12.5 is required. See START_HERE.md.'
    }

    & uv sync --frozen --package shelfpilot-api --extra dev --python 3.12
    if ($LASTEXITCODE -ne 0) {
        throw "Dependency setup failed with exit code $LASTEXITCODE."
    }

    Write-Host 'Python environment and locked dependencies are ready.'
}
finally {
    Pop-Location
}
