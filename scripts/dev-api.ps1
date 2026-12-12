param(
    [ValidateRange(1024, 65535)]
    [int]$Port = 8000
)

$ErrorActionPreference = 'Stop'
$repositoryRoot = Split-Path -Parent $PSScriptRoot

Push-Location -LiteralPath $repositoryRoot
try {
    Write-Host "Starting the local API on 127.0.0.1:${Port}."
    $serverArguments = @(
        'run', '--frozen', '--package', 'shelfpilot-api', '--extra', 'dev',
        'uvicorn', 'shelfpilot_api.main:app', '--reload',
        '--host', '127.0.0.1', '--port', $Port.ToString()
    )
    & uv @serverArguments
    if ($LASTEXITCODE -ne 0) {
        throw "API process exited with code $LASTEXITCODE."
    }
}
finally {
    Pop-Location
}
