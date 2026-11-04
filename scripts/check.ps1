param(
    [switch]$SetupOnly
)

$ErrorActionPreference = 'Stop'
$repositoryRoot = Split-Path -Parent $PSScriptRoot

function Invoke-UvCheck {
    param(
        [string[]]$CheckArguments
    )

    & uv run --frozen --package shelfpilot-api --extra dev @CheckArguments
    if ($LASTEXITCODE -ne 0) {
        throw ("Check failed with exit code {0}: {1}" -f $LASTEXITCODE, ($CheckArguments -join ' '))
    }
}

Push-Location -LiteralPath $repositoryRoot
try {
    Invoke-UvCheck -CheckArguments @(
        'python', '-m', 'ruff', 'check',
        '--config', 'services/api/pyproject.toml', 'services/api'
    )
    Invoke-UvCheck -CheckArguments @(
        'python', '-m', 'ruff', 'format', '--check',
        '--config', 'services/api/pyproject.toml', 'services/api'
    )
    Invoke-UvCheck -CheckArguments @(
        'python', '-m', 'mypy',
        '--config-file', 'services/api/pyproject.toml', 'services/api/src'
    )
    Invoke-UvCheck -CheckArguments @(
        'python', '-c',
        "import fastapi, httpx, pytest, uvicorn, shelfpilot_api; print('Package imports OK')"
    )

    if ($SetupOnly) {
        Write-Host 'Setup checks passed. Application tests NOT RUN (typing files are placeholders).'
    }
    else {
        Write-Host 'Running application tests. Empty test files intentionally fail this check.'
        Invoke-UvCheck -CheckArguments @(
            'python', '-m', 'pytest',
            '-c', 'services/api/pyproject.toml', 'services/api/tests'
        )
    }
}
finally {
    Pop-Location
}
