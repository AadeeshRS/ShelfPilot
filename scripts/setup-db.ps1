$ErrorActionPreference = 'Stop'
$repositoryRoot = Split-Path -Parent $PSScriptRoot

function New-LocalPassword {
    $bytes = New-Object byte[] 32
    $generator = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try {
        $generator.GetBytes($bytes)
        return [System.BitConverter]::ToString($bytes).Replace('-', '').ToLowerInvariant()
    }
    finally {
        $generator.Dispose()
    }
}

Push-Location -LiteralPath $repositoryRoot
try {
    & docker info --format '{{.ServerVersion}}'
    if ($LASTEXITCODE -ne 0) {
        throw 'Open Docker Desktop and wait until its engine is running.'
    }

    $postgresEnv = Join-Path $repositoryRoot '.env.postgres'
    $applicationEnv = Join-Path $repositoryRoot '.env.database'
    $hasPostgresEnv = Test-Path -LiteralPath $postgresEnv
    $hasApplicationEnv = Test-Path -LiteralPath $applicationEnv

    if ($hasPostgresEnv -ne $hasApplicationEnv) {
        throw 'One local DB credential file is missing. Restore the matching file; setup will not overwrite credentials.'
    }

    if (-not $hasPostgresEnv) {
        $volumeNames = & docker volume ls --format '{{.Name}}'
        if ($LASTEXITCODE -ne 0) {
            throw 'Could not inspect existing Docker volumes.'
        }
        if ('shelfpilot-local_postgres_data' -in $volumeNames) {
            throw 'Existing PostgreSQL data found without credential files. Restore credentials; do not delete the volume.'
        }

        $adminPassword = New-LocalPassword
        $applicationPassword = New-LocalPassword
        $encoding = New-Object System.Text.UTF8Encoding($false)
        $postgresContent = @(
            "POSTGRES_PASSWORD=$adminPassword",
            "SHELFPILOT_APP_PASSWORD=$applicationPassword",
            ''
        ) -join [Environment]::NewLine
        $applicationContent = @(
            "DATABASE_URL=postgresql+psycopg://shelfpilot_app:$($applicationPassword)@127.0.0.1:5433/shelfpilot",
            ''
        ) -join [Environment]::NewLine
        [System.IO.File]::WriteAllText($postgresEnv, $postgresContent, $encoding)
        [System.IO.File]::WriteAllText($applicationEnv, $applicationContent, $encoding)
        Write-Host 'Created private local credential files. Passwords are not printed.'
    }

    $composeArguments = @(
        'compose', '--env-file', '.env.postgres', '-f', 'infra/compose.yaml',
        'up', '-d', '--wait', '--wait-timeout', '90', 'postgres'
    )
    & docker @composeArguments
    if ($LASTEXITCODE -ne 0) {
        throw 'PostgreSQL setup failed. Credentials and any existing data have been preserved.'
    }

    Write-Host 'Local PostgreSQL is healthy. Use the connection settings in .env.database.'
}
finally {
    Pop-Location
}
