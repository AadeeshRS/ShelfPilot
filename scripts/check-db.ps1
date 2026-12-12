$ErrorActionPreference = 'Stop'
$repositoryRoot = Split-Path -Parent $PSScriptRoot

Push-Location -LiteralPath $repositoryRoot
try {
    Write-Host 'Checking the local PostgreSQL connection and app role.'
    $testArguments = @(
        'run', '--frozen', '--package', 'shelfpilot-api', '--extra', 'dev',
        'python', '-m', 'pytest', '-c', 'services/api/pyproject.toml',
        '-o', 'addopts=-ra', '-m', 'integration',
        'services/api/tests/integration'
    )
    & uv @testArguments
    if ($LASTEXITCODE -ne 0) {
        throw "PostgreSQL integration check failed with exit code $LASTEXITCODE."
    }
}
finally {
    Pop-Location
}
