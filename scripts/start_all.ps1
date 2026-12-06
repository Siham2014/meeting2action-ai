<#
.SYNOPSIS
    Lance l'application complete MEETING2ACTION AI (Backend FastAPI + Frontend Vite) en local.

.DESCRIPTION
    Compatible Windows PowerShell 5.1 et PowerShell 7+.
    Configure automatiquement CORS_ORIGINS pour inclure le port Vite choisi
    (5173 par defaut) et lance FastAPI (port 8000) ainsi que Vite sans mode mock.
#>

[CmdletBinding()]
param(
    [int]$BackendPort = 8000,
    [int]$FrontendPort = 5173,
    [ValidateSet("application", "demo")]
    [string]$DataProfile = "application",
    [switch]$UseMock,
    [switch]$SeedDemo,
    [switch]$BackendOnly,
    [switch]$FrontendOnly,
    [ValidateSet("organizer", "collaborator", "viewer")]
    [string]$DemoRole = "organizer",
    [string]$N8nWebhookUrl = ""
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RepoRoot = Split-Path -Parent $ScriptDir
$BackendDir = Join-Path $RepoRoot "backend"
$FrontendDir = Join-Path $RepoRoot "frontend"

function Resolve-BackendPython {
    $candidates = @(
        (Join-Path $RepoRoot ".venv\Scripts\python.exe"),
        (Join-Path $BackendDir ".venv\Scripts\python.exe"),
        "C:\Users\pc\Desktop\meeting2action-backend\backend\.venv\Scripts\python.exe"
    )
    foreach ($c in $candidates) {
        if (Test-Path $c) { return $c }
    }
    $pyCmd = Get-Command python -ErrorAction SilentlyContinue
    if ($null -ne $pyCmd) { return $pyCmd.Source }
    throw "Aucun interpreteur Python trouve. Creez backend\.venv et installez backend\requirements.txt."
}

$procs = New-Object System.Collections.Generic.List[System.Diagnostics.Process]

try {
    if (-not $FrontendOnly) {
        $py = Resolve-BackendPython
        Write-Host "[Backend] Python : $py" -ForegroundColor Cyan

        if ($SeedDemo -and $DataProfile -ne "demo") {
            throw "-SeedDemo nécessite -DataProfile demo pour ne pas écrire dans la base application."
        }

        $databaseName = if ($DataProfile -eq "demo") { "meeting2action-demo.db" } else { "meeting2action-app.db" }
        $databasePath = (Join-Path $BackendDir ("data\" + $databaseName)).Replace("\", "/")
        $env:DATABASE_URL = "sqlite:///$databasePath"
        $env:N8N_WEBHOOK_URL = ""
        Write-Host "[Backend] Profil SQLite: $DataProfile ($databaseName)" -ForegroundColor Cyan

        if ($SeedDemo) {
            Write-Host "[Backend] Initialisation du jeu de demo (seed_demo.py)..." -ForegroundColor Yellow
            Push-Location $BackendDir
            try {
                & $py ".\demo\seed_demo.py"
                if ($LASTEXITCODE -ne 0) { throw "Echec de seed_demo.py (code $LASTEXITCODE)" }
            } finally {
                Pop-Location
            }
        }

        $corsValue = "http://localhost:$FrontendPort,http://127.0.0.1:$FrontendPort,http://localhost:5173,http://127.0.0.1:5173"
        $env:CORS_ORIGINS = $corsValue
        if (-not [string]::IsNullOrWhiteSpace($N8nWebhookUrl)) {
            $env:N8N_WEBHOOK_URL = $N8nWebhookUrl
            Write-Host "[Backend] N8N_WEBHOOK_URL configure (simulation n8n)." -ForegroundColor Yellow
        }

        Write-Host "[Backend] Demarrage FastAPI sur http://127.0.0.1:$BackendPort (CORS=$corsValue)..." -ForegroundColor Green
        $backendProc = Start-Process -FilePath $py `
            -ArgumentList @("-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "$BackendPort") `
            -WorkingDirectory $BackendDir `
            -PassThru
        $procs.Add($backendProc)

        $healthy = $false
        for ($i = 0; $i -lt 30; $i++) {
            try {
                $r = Invoke-WebRequest -Uri "http://127.0.0.1:$BackendPort/api/health" -UseBasicParsing -TimeoutSec 2 -ErrorAction Stop
                if ($r.StatusCode -eq 200) { $healthy = $true; break }
            } catch {
                Start-Sleep -Milliseconds 500
            }
        }
        if (-not $healthy) {
            throw "Le backend FastAPI n'a pas repondu sur http://127.0.0.1:$BackendPort/api/health"
        }
        Write-Host "[Backend] Pret : http://127.0.0.1:$BackendPort/docs" -ForegroundColor Green
    }

    if (-not $BackendOnly) {
        if (-not (Test-Path (Join-Path $FrontendDir "node_modules"))) {
            throw "frontend\node_modules absent. Executez 'npm install' dans frontend\ avant de lancer."
        }

        $env:VITE_USE_MOCK = if ($UseMock) { "true" } else { "false" }
        $env:VITE_API_BASE_URL = "http://127.0.0.1:$BackendPort/api"
        $env:VITE_DEMO_ROLE = $DemoRole

        Write-Host "[Frontend] Demarrage Vite sur http://127.0.0.1:$FrontendPort (VITE_USE_MOCK=$($env:VITE_USE_MOCK), role=$DemoRole)..." -ForegroundColor Green
        $npmCmd = (Get-Command npm.cmd -ErrorAction Stop).Source
        $frontendProc = Start-Process -FilePath $npmCmd `
            -ArgumentList @("run", "dev", "--", "--host", "127.0.0.1", "--port", "$FrontendPort") `
            -WorkingDirectory $FrontendDir `
            -PassThru
        $procs.Add($frontendProc)
    }

    Write-Host ""
    Write-Host "MEETING2ACTION AI est demarre." -ForegroundColor Cyan
    if (-not $FrontendOnly) { Write-Host "  - API Docs : http://127.0.0.1:$BackendPort/docs" }
    if (-not $BackendOnly)  { Write-Host "  - Frontend : http://127.0.0.1:$FrontendPort" }
    Write-Host "Appuyez sur Entree pour arreter les serveurs lances..." -ForegroundColor Yellow
    [void](Read-Host)
} finally {
    foreach ($p in $procs) {
        if ($null -ne $p -and -not $p.HasExited) {
            Write-Host "Arret du processus PID $($p.Id)..." -ForegroundColor DarkGray
            Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue
        }
    }
}
