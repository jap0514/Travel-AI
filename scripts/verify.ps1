param(
    [switch]$SkipJava,
    [switch]$SkipPython,
    [switch]$SkipFrontend
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot

function Invoke-Step {
    param(
        [string]$Name,
        [scriptblock]$Action
    )

    Write-Host "`n==> $Name" -ForegroundColor Cyan
    & $Action
    if ($LASTEXITCODE -ne 0) {
        throw "$Name failed with exit code $LASTEXITCODE"
    }
}

Push-Location $RepoRoot
try {
    Invoke-Step "Check tracked local artifacts" {
        $tracked = git ls-files
        $forbidden = $tracked | Where-Object {
            $_ -match '(^|/)(\.env$|\.env\.(?!example$)|\.runtime_deps/|\.mem0_home/|mem0_qdrant_db/|project\.private\.config\.json$)'
        }
        if ($forbidden) {
            $forbidden | ForEach-Object { Write-Host "  $_" -ForegroundColor Red }
            throw "Local runtime files or private configuration are tracked."
        }
        git diff --check
        git diff --cached --check
    }

    if (-not $SkipJava) {
        Invoke-Step "Java build and tests" {
            Push-Location (Join-Path $RepoRoot "Travel/AI_travel")
            try {
                mvn -B -ntp test
            }
            finally {
                Pop-Location
            }
        }
    }

    if (-not $SkipPython) {
        Invoke-Step "Python syntax and unit tests" {
            Push-Location (Join-Path $RepoRoot "Travel_python/travel_ai_python")
            try {
                python -m compileall -q app web_app.py main.py ../../evaluation
                python -m pytest -q tests
            }
            finally {
                Pop-Location
            }
        }
    }

    if (-not $SkipFrontend) {
        Invoke-Step "Frontend H5 build" {
            Push-Location (Join-Path $RepoRoot "travel-mp/travel")
            try {
                $npmCommand = Get-Command npm.cmd -ErrorAction SilentlyContinue
                if ($npmCommand) {
                    & $npmCommand.Source run build:h5
                    & $npmCommand.Source run build:mp-weixin
                }
                else {
                    npm run build:h5
                    npm run build:mp-weixin
                }
            }
            finally {
                Pop-Location
            }
        }
    }

    Write-Host "`nAll requested checks passed." -ForegroundColor Green
}
finally {
    Pop-Location
}
