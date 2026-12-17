<#
.SYNOPSIS
    Demarre MEETING2ACTION AI pour la reunion en direct (Ollama + FastAPI + frontend).

.DESCRIPTION
    Compatible Windows PowerShell 5.1 et PowerShell 7+. N'installe rien et ne
    telecharge aucun modele : il verifie et signale ce qui manque.
    - Ollama : verifie le service et le modele Qwen (EXTRACTION_MODE=llm), sinon
      retombe sur le moteur de regles (-Rules).
    - Base : profil "application" par defaut (jamais ecrasee), ou "demo".
    - Notifications : TOUJOURS simulation_only sauf si -RealEmail est fourni
      avec -N8nNotifyUrl, -AllowedRecipients (boites de TEST) et la variable
      d'environnement M2A_WEBHOOK_TOKEN deja definie dans votre session.
    - Reglage du jeton : il n'est jamais ecrit sur disque ni affiche.

.EXAMPLE
    .\scripts\start_live.ps1
    .\scripts\start_live.ps1 -Rules -DataProfile demo
    $env:M2A_WEBHOOK_TOKEN = "<jeton>"
    .\scripts\start_live.ps1 -N8nNotifyUrl "https://<instance>.app.n8n.cloud/webhook/m2a-meeting-notify"
#>

[CmdletBinding()]
param(
    [int]$BackendPort = 8000,
    [int]$FrontendPort = 5173,
    [ValidateSet("application", "demo")]
    [string]$DataProfile = "application",
    [string]$Model = "qwen2.5:1.5b-instruct",
    [switch]$Rules,
    [string]$SttModel = "base",
    [string]$N8nNotifyUrl = "",
    [switch]$RealEmail,
    [string]$AllowedRecipients = ""
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RepoRoot = Split-Path -Parent $ScriptDir
$BackendDir = Join-Path $RepoRoot "backend"
$FrontendDir = Join-Path $RepoRoot "frontend"

function Resolve-BackendPython {
    foreach ($c in @((Join-Path $RepoRoot ".venv\Scripts\python.exe"), (Join-Path $BackendDir ".venv\Scripts\python.exe"))) {
        if (Test-Path $c) { return $c }
    }
    $cmd = Get-Command python -ErrorAction SilentlyContinue
    if ($null -ne $cmd) { return $cmd.Source }
    throw "Aucun Python trouve. Creez .venv et installez backend\requirements.txt."
}

$procs = New-Object System.Collections.Generic.List[System.Diagnostics.Process]
try {
    $py = Resolve-BackendPython
    Write-Host "[Python] $py" -ForegroundColor Cyan

    # --- Reconnaissance vocale locale (facultative) ---
    & $py -c "import faster_whisper" 2>$null
    if ($LASTEXITCODE -eq 0) {
        Write-Host "[STT] faster-whisper present (modele $SttModel, telecharge au premier usage)." -ForegroundColor Green
        $env:STT_PROVIDER = "faster-whisper"
    } else {
        Write-Host "[STT] faster-whisper absent : saisie manuelle uniquement. Pour l'installer :  $py -m pip install -r backend\requirements-live.txt" -ForegroundColor Yellow
    }
    $env:STT_MODEL = $SttModel

    # --- Ollama / Qwen ---
    if ($Rules) {
        $env:EXTRACTION_MODE = "rules"; $env:LLM_PROVIDER = "stub"
        Write-Host "[IA] Moteur de regles (hors ligne)." -ForegroundColor Yellow
    } else {
        $ollamaOk = $false
        try {
            $tags = Invoke-RestMethod -Uri "http://localhost:11434/api/tags" -TimeoutSec 3
            $ollamaOk = $true
            $names = @($tags.models | ForEach-Object { $_.name })
            if ($names -notcontains $Model) {
                Write-Host "[IA] Modele '$Model' absent d'Ollama. Executez :  ollama pull $Model   (repli regles automatique en attendant)" -ForegroundColor Yellow
            }
        } catch {
            Write-Host "[IA] Ollama injoignable sur http://localhost:11434. Lancez :  ollama serve   (repli sur les regles)." -ForegroundColor Yellow
        }
        if ($ollamaOk) {
            $env:EXTRACTION_MODE = "llm"; $env:LLM_PROVIDER = "ollama"; $env:LLM_MODEL = $Model
            $env:LLM_BASE_URL = "http://localhost:11434"; $env:LLM_TIMEOUT_SECONDS = "60"
            Write-Host "[IA] Ollama + $Model (repli regles automatique si une analyse echoue)." -ForegroundColor Green
        } else {
            $env:EXTRACTION_MODE = "rules"; $env:LLM_PROVIDER = "stub"
        }
    }

    # --- Notifications : simulation par defaut ---
    $env:NOTIFICATIONS_MODE = "simulation_only"
    $env:APP_BASE_URL = "http://localhost:$FrontendPort"
    if ($N8nNotifyUrl) {
        $env:N8N_NOTIFY_WEBHOOK_URL = $N8nNotifyUrl
        if ($env:M2A_WEBHOOK_TOKEN) { $env:N8N_WEBHOOK_TOKEN = $env:M2A_WEBHOOK_TOKEN }
        Write-Host "[n8n] Webhook de notification configure (jeton: $(if ($env:N8N_WEBHOOK_TOKEN) {'present'} else {'ABSENT'}))." -ForegroundColor Cyan
    }
    if ($RealEmail) {
        if (-not $N8nNotifyUrl -or -not $AllowedRecipients -or -not $env:N8N_WEBHOOK_TOKEN) {
            throw "-RealEmail exige -N8nNotifyUrl, -AllowedRecipients (boites de test) et M2A_WEBHOOK_TOKEN dans la session."
        }
        $env:NOTIFICATIONS_MODE = "real_email"; $env:NOTIFY_ALLOWED_RECIPIENTS = $AllowedRecipients
        Write-Host "[n8n] ENVOI REEL active pour: $AllowedRecipients (liste blanche)." -ForegroundColor Red
    } else {
        Write-Host "[n8n] Mode simulation_only : aucun e-mail reel." -ForegroundColor Green
    }

    # --- Base de donnees (jamais supprimee) ---
    $dbName = if ($DataProfile -eq "demo") { "meeting2action-demo.db" } else { "meeting2action-app.db" }
    $env:DATABASE_URL = "sqlite:///" + (Join-Path $BackendDir ("data\" + $dbName)).Replace("\", "/")
    $env:N8N_WEBHOOK_URL = ""   # evenements d'actions historiques : inchanges (simulation)
    $env:CORS_ORIGINS = "http://localhost:$FrontendPort,http://127.0.0.1:$FrontendPort"
    Write-Host "[DB] $dbName (profil $DataProfile ; nouvelles tables ajoutees sans toucher aux donnees)" -ForegroundColor Cyan

    $backend = Start-Process -FilePath $py -ArgumentList @("-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "$BackendPort") `
        -WorkingDirectory $BackendDir -PassThru
    $procs.Add($backend)
    $healthy = $false
    for ($i = 0; $i -lt 40; $i++) {
        try {
            $r = Invoke-WebRequest -Uri "http://127.0.0.1:$BackendPort/api/health" -UseBasicParsing -TimeoutSec 2
            if ($r.StatusCode -eq 200) { $healthy = $true; break }
        } catch { Start-Sleep -Milliseconds 500 }
    }
    if (-not $healthy) { throw "Le backend ne repond pas sur le port $BackendPort." }
    Write-Host "[Backend] http://127.0.0.1:$BackendPort/docs" -ForegroundColor Green

    if (-not (Test-Path (Join-Path $FrontendDir "node_modules"))) { throw "Executez 'npm install' dans frontend\ d'abord." }
    $env:VITE_USE_MOCK = "false"
    $env:VITE_API_BASE_URL = "http://127.0.0.1:$BackendPort/api"
    $env:VITE_DEMO_ROLE = "organizer"
    $npm = (Get-Command npm.cmd -ErrorAction Stop).Source
    $front = Start-Process -FilePath $npm -ArgumentList @("run", "dev", "--", "--host", "127.0.0.1", "--port", "$FrontendPort") `
        -WorkingDirectory $FrontendDir -PassThru
    $procs.Add($front)

    Write-Host ""
    Write-Host "Reunion en direct : http://localhost:$FrontendPort/meetings/live" -ForegroundColor Cyan
    Write-Host "Le micro n'est demande qu'apres votre consentement explicite (localhost autorise getUserMedia)." -ForegroundColor Cyan
    Write-Host "Appuyez sur Entree pour arreter les serveurs lances par ce script..." -ForegroundColor Yellow
    [void](Read-Host)
} finally {
    foreach ($p in $procs) {
        if ($null -ne $p -and -not $p.HasExited) { Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue }
    }
}
