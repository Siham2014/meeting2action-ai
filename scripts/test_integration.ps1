<#
.SYNOPSIS
    Execute la verification d'integration complete (n8n + backend FastAPI + CORS + frontend build).

.DESCRIPTION
    Compatible Windows PowerShell 5.1 et PowerShell 7+.
    Par defaut :
      1. Valide les workflows n8n hors ligne (validate_workflows.py).
      2. Execute la suite pytest du backend (backend/tests).
      3. Verifie le build production du frontend (tsc -b && vite build).
      4. Si -RunLiveApi est passe, teste en HTTP reel contre un backend temporaire
         utilisant sa propre base SQLite sous %TEMP%.
         Un -BackendUri fourni est refuse sans -AllowWritesToTarget.
         - /api/health et /openapi.json
         - Preflight CORS pour http://localhost:3000 et http://localhost:5173
         - Parcours complet : meeting -> extract -> patch -> approve -> status -> submit -> review -> history -> dashboard
      5. Optionnel : si -N8nWebhookUrl est fourni explicitement, envoie un payload action.approved simule (email_sent=false).
#>

[CmdletBinding()]
param(
    [switch]$RunLiveApi,
    [string]$BackendUri = "",
    [switch]$AllowWritesToTarget,
    [int]$TempPort = 8015,
    [switch]$SkipPytest,
    [switch]$SkipFrontendBuild,
    [string]$N8nWebhookUrl = "",
    [string]$N8nHeaderName = "X-M2A-Webhook-Token",
    [string]$N8nHeaderToken = $env:M2A_WEBHOOK_TOKEN
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

if (-not [string]::IsNullOrWhiteSpace($BackendUri) -and -not $AllowWritesToTarget) {
    throw "Le parcours API écrit des données. Pour cibler un backend partagé, ajoutez explicitement -AllowWritesToTarget."
}

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RepoRoot = Split-Path -Parent $ScriptDir
$BackendDir = Join-Path $RepoRoot "backend"
$FrontendDir = Join-Path $RepoRoot "frontend"
$N8nValidator = Join-Path $RepoRoot "n8n\scripts\validate_workflows.py"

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
    throw "Aucun interpreteur Python trouve."
}

function Invoke-ApiJson {
    param(
        [Parameter(Mandatory)][string]$Method,
        [Parameter(Mandatory)][string]$Uri,
        $BodyObj = $null,
        [hashtable]$Headers = @{}
    )
    $bytes = $null
    $contentType = $null
    if ($null -ne $BodyObj) {
        $json = $BodyObj | ConvertTo-Json -Depth 8
        $bytes = [System.Text.Encoding]::UTF8.GetBytes($json)
        $contentType = "application/json; charset=utf-8"
    }
    $params = @{
        Method          = $Method
        Uri             = $Uri
        Headers         = $Headers
        UseBasicParsing = $true
        ErrorAction     = "Stop"
    }
    if ($null -ne $bytes) {
        $params["Body"] = $bytes
        $params["ContentType"] = $contentType
    }
    $resp = Invoke-WebRequest @params
    $text = [string]$resp.Content
    if ($null -ne $resp.RawContentStream) {
        try {
            $text = [System.Text.Encoding]::UTF8.GetString($resp.RawContentStream.ToArray())
        } catch {}
    }
    return [pscustomobject]@{
        StatusCode = [int]$resp.StatusCode
        Headers    = $resp.Headers
        Body       = ($text | ConvertFrom-Json)
    }
}

$py = Resolve-BackendPython

Write-Host "=== 1/4 Validation n8n hors ligne ===" -ForegroundColor Cyan
& $py $N8nValidator
if ($LASTEXITCODE -ne 0) { throw "validate_workflows.py a echoue" }

if (-not $SkipPytest) {
    Write-Host ""
    Write-Host "=== 2/4 Tests backend pytest ===" -ForegroundColor Cyan
    & $py -m pytest (Join-Path $BackendDir "tests") -q --rootdir=$BackendDir
    if ($LASTEXITCODE -ne 0) { throw "pytest backend a echoue" }
}

if (-not $SkipFrontendBuild) {
    Write-Host ""
    Write-Host "=== 3/4 Build production frontend ===" -ForegroundColor Cyan
    npm --prefix $FrontendDir run build
    if ($LASTEXITCODE -ne 0) { throw "npm run build a echoue" }
}

if ($RunLiveApi -or -not [string]::IsNullOrWhiteSpace($BackendUri)) {
    Write-Host ""
    Write-Host "=== 4/4 Verification HTTP bout en bout + CORS ===" -ForegroundColor Cyan

    $tempProc = $null
    $tempDb = $null
    $targetUri = $BackendUri
    $previousDatabaseUrl = $env:DATABASE_URL
    $previousCorsOrigins = $env:CORS_ORIGINS
    $previousN8nWebhookUrl = $env:N8N_WEBHOOK_URL

    try {
        if ([string]::IsNullOrWhiteSpace($targetUri)) {
            $tempDb = Join-Path ([System.IO.Path]::GetTempPath()) ("m2a_int_" + [Guid]::NewGuid().ToString("N") + ".db")
            $env:DATABASE_URL = "sqlite:///" + ($tempDb -replace "\\", "/")
            $env:CORS_ORIGINS = "http://localhost:3000,http://127.0.0.1:3000,http://localhost:5173,http://127.0.0.1:5173"
            $env:N8N_WEBHOOK_URL = ""
            $targetUri = "http://127.0.0.1:$TempPort"

            $tempProc = Start-Process -FilePath $py `
                -ArgumentList @("-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "$TempPort") `
                -WorkingDirectory $BackendDir `
                -PassThru

            $ready = $false
            for ($i = 0; $i -lt 30; $i++) {
                try {
                    $h = Invoke-WebRequest -Uri "$targetUri/api/health" -UseBasicParsing -TimeoutSec 2 -ErrorAction Stop
                    if ($h.StatusCode -eq 200) { $ready = $true; break }
                } catch {
                    Start-Sleep -Milliseconds 500
                }
            }
            if (-not $ready) { throw "Backend temporaire non pret sur $targetUri" }
        }

        $health = Invoke-ApiJson -Method "Get" -Uri "$targetUri/api/health"
        if ($health.Body.status -ne "ok") { throw "/api/health invalide" }
        Write-Host "[OK] /api/health -> ok" -ForegroundColor Green

        foreach ($origin in @("http://localhost:3000", "http://localhost:5173")) {
            $corsResp = Invoke-WebRequest -Method "Options" -Uri "$targetUri/api/meetings" -Headers @{
                "Origin"                         = $origin
                "Access-Control-Request-Method"  = "POST"
                "Access-Control-Request-Headers" = "content-type,x-demo-role"
            } -UseBasicParsing -ErrorAction Stop
            $allowOrigin = $corsResp.Headers["Access-Control-Allow-Origin"]
            if ($allowOrigin -ne $origin) {
                throw "CORS manquant pour $origin (recu: '$allowOrigin')"
            }
            Write-Host "[OK] CORS preflight accepte pour $origin" -ForegroundColor Green
        }

        $orgHeaders = @{ "X-Demo-Role" = "organizer" }
        $colHeaders = @{ "X-Demo-Role" = "collaborator" }

        $meeting = (Invoke-ApiJson -Method "Post" -Uri "$targetUri/api/meetings" -Headers $orgHeaders -BodyObj @{
            title        = "Reunion test integration"
            participants = @("Sara", "Youssef", "Amine")
            transcript   = "Sara : Il faut finaliser les maquettes avant vendredi."
        }).Body
        Write-Host "[OK] POST /api/meetings -> $($meeting.id)" -ForegroundColor Green

        $extracted = (Invoke-ApiJson -Method "Post" -Uri "$targetUri/api/meetings/$($meeting.id)/extract" -Headers $orgHeaders).Body
        if ($extracted.proposals.Count -lt 1) { throw "Aucune proposition extraite" }
        $propId = $extracted.proposals[0].id
        Write-Host "[OK] POST /api/meetings/{id}/extract -> $($extracted.proposals.Count) proposition(s)" -ForegroundColor Green

        $null = Invoke-ApiJson -Method "Patch" -Uri "$targetUri/api/proposals/$propId" -Headers $orgHeaders -BodyObj @{
            assignee = "Sara"
            due_date = "2026-12-12"
        }
        $action = (Invoke-ApiJson -Method "Post" -Uri "$targetUri/api/proposals/$propId/approve" -Headers $orgHeaders -BodyObj @{
            reviewer = "Organisateur"
            assignee = "Sara"
            due_date = "2026-12-12"
        }).Body
        if ($action.status -ne "TODO") { throw "Statut attendu TODO, recu $($action.status)" }
        Write-Host "[OK] POST /api/proposals/{id}/approve -> action $($action.id) (TODO)" -ForegroundColor Green

        $null = Invoke-ApiJson -Method "Patch" -Uri "$targetUri/api/actions/$($action.id)/status" -Headers $colHeaders -BodyObj @{
            actor  = "Sara"
            status = "IN_PROGRESS"
        }
        $null = Invoke-ApiJson -Method "Post" -Uri "$targetUri/api/actions/$($action.id)/submit" -Headers $colHeaders -BodyObj @{
            actor      = "Sara"
            proof_link = "https://example.invalid/proof"
            comment    = "Maquettes livrees"
        }
        $reviewed = (Invoke-ApiJson -Method "Post" -Uri "$targetUri/api/actions/$($action.id)/review" -Headers $orgHeaders -BodyObj @{
            reviewer = "Organisateur"
            decision = "approve"
            comment  = "Valide"
        }).Body
        if ($reviewed.status -ne "APPROVED") { throw "Statut attendu APPROVED, recu $($reviewed.status)" }
        Write-Host "[OK] Cycle action TODO -> IN_PROGRESS -> IN_REVIEW -> APPROVED" -ForegroundColor Green

        $history = (Invoke-ApiJson -Method "Get" -Uri "$targetUri/api/actions/$($action.id)/history" -Headers $orgHeaders).Body
        $dash = (Invoke-ApiJson -Method "Get" -Uri "$targetUri/api/dashboard" -Headers $orgHeaders).Body
        if ($history.items.Count -lt 4 -or $dash.approved -lt 1) {
            throw "Historique ou dashboard incoherent"
        }
        Write-Host "[OK] History ($($history.items.Count) events) + Dashboard (total=$($dash.total_actions), approved=$($dash.approved))" -ForegroundColor Green
    } finally {
        if ($null -ne $tempProc -and -not $tempProc.HasExited) {
            Stop-Process -Id $tempProc.Id -Force -ErrorAction SilentlyContinue
        }
        if ($null -ne $tempDb -and (Test-Path $tempDb)) {
            Write-Host "[INFO] Base SQLite de test conservee : $tempDb" -ForegroundColor DarkGray
        }
        if ($null -eq $previousDatabaseUrl) { Remove-Item Env:\DATABASE_URL -ErrorAction SilentlyContinue } else { $env:DATABASE_URL = $previousDatabaseUrl }
        if ($null -eq $previousCorsOrigins) { Remove-Item Env:\CORS_ORIGINS -ErrorAction SilentlyContinue } else { $env:CORS_ORIGINS = $previousCorsOrigins }
        if ($null -eq $previousN8nWebhookUrl) { Remove-Item Env:\N8N_WEBHOOK_URL -ErrorAction SilentlyContinue } else { $env:N8N_WEBHOOK_URL = $previousN8nWebhookUrl }
    }
}

if (-not [string]::IsNullOrWhiteSpace($N8nWebhookUrl)) {
    Write-Host ""
    Write-Host "=== Bonus : Test webhook n8n simule ===" -ForegroundColor Cyan
    $headers = @{}
    if (-not [string]::IsNullOrWhiteSpace($N8nHeaderToken)) {
        $headers[$N8nHeaderName] = $N8nHeaderToken
    }
    $samplePayload = Get-Content -Raw -Encoding UTF8 (Join-Path $RepoRoot "n8n\examples\01_action_approved.json")
    $bytes = [System.Text.Encoding]::UTF8.GetBytes($samplePayload)
    $resp = Invoke-WebRequest -Method "Post" -Uri $N8nWebhookUrl -ContentType "application/json; charset=utf-8" -Headers $headers -Body $bytes -UseBasicParsing -ErrorAction Stop
    $body = $resp.Content | ConvertFrom-Json
    if ([int]$resp.StatusCode -ne 200 -or $body.email_sent -ne $false) {
        throw "Reponse n8n inattendue"
    }
    Write-Host "[OK] Webhook n8n HTTP 200 (email_sent=false, template=$($body.notification_template))" -ForegroundColor Green
}

Write-Host ""
Write-Host "INTEGRATION CHECKS : PASS" -ForegroundColor Green
