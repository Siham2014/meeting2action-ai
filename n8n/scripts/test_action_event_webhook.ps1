<#
.SYNOPSIS
    Teste sequentiellement le webhook M2A_ACTION_EVENT (Test URL ou Production URL securisee).

.DESCRIPTION
    Script compatible Windows PowerShell 5.1 et PowerShell 7+.
    Envoie au maximum UNE requete HTTP par confirmation utilisateur :
      - En mode Test URL (/webhook-test/...), l'ecoute expire apres 1 requete ou ~120s.
      - En mode Production URL (/webhook/...), le workflow de demo doit etre securise
        (ex. Header Auth via $env:M2A_WEBHOOK_TOKEN) et active apres autorisation explicite.

    Par defaut, teste les 4 cas restants apres validation de action.created et action.submitted :
      1. action.approved (01_action_approved.json -> HTTP 200)
      2. action.blocked  (02_action_blocked.json  -> HTTP 200)
      3. action.unknown  (evenement inconnu        -> HTTP 400 UNSUPPORTED_EVENT_TYPE)
      4. champ manquant  (assignee absent          -> HTTP 400 MISSING_REQUIRED_FIELDS)

    Ajoutez -IncludeCreated et/ou -IncludeSubmitted (ou -AllCases) pour rejouer tous les cas.
    Aucun secret n'est stocke dans le script ni dans Git.
#>

[CmdletBinding()]
param(
    [string]$WebhookUrl = "https://siham-alyassoul.app.n8n.cloud/webhook-test/m2a-action-event",
    [string]$HeaderName = "X-M2A-Webhook-Token",
    [string]$AuthToken = $env:M2A_WEBHOOK_TOKEN,
    [switch]$PromptForToken,
    [switch]$IncludeCreated,
    [switch]$IncludeSubmitted,
    [switch]$AllCases
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$N8nRoot = Split-Path -Parent $ScriptDir
$ExamplesDir = Join-Path $N8nRoot "examples"

if ($PromptForToken -and [string]::IsNullOrEmpty($AuthToken)) {
    $secure = Read-Host -Prompt "Entrez le jeton Header Auth ($HeaderName)" -AsSecureString
    $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
    try {
        $AuthToken = [Runtime.InteropServices.Marshal]::PtrToStringAuto($bstr)
    } finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
    }
}

$isTestUrl = $WebhookUrl -match "/webhook-test/"

function Invoke-M2AWebhookRequest {
    param(
        [Parameter(Mandatory)][string]$Uri,
        [Parameter(Mandatory)][string]$JsonBody,
        [string]$AuthHeaderName,
        [string]$AuthHeaderValue
    )

    $bytes = [System.Text.Encoding]::UTF8.GetBytes($JsonBody)
    $headers = @{}
    if (-not [string]::IsNullOrEmpty($AuthHeaderName) -and -not [string]::IsNullOrEmpty($AuthHeaderValue)) {
        $headers[$AuthHeaderName] = $AuthHeaderValue
    }

    $statusCode = $null
    $rawBody = ""
    $transportError = $null

    try {
        $params = @{
            Method          = "Post"
            Uri             = $Uri
            ContentType     = "application/json; charset=utf-8"
            Body            = $bytes
            UseBasicParsing = $true
        }
        if ($headers.Count -gt 0) {
            $params["Headers"] = $headers
        }
        $resp = Invoke-WebRequest @params
        $statusCode = [int]$resp.StatusCode
        $rawBody = [string]$resp.Content
    } catch {
        $webResp = $_.Exception.Response
        if ($null -ne $webResp) {
            $statusCode = [int]$webResp.StatusCode
            if ($null -ne $_.ErrorDetails -and -not [string]::IsNullOrEmpty($_.ErrorDetails.Message)) {
                $rawBody = [string]$_.ErrorDetails.Message
            } elseif ($webResp -is [System.Net.HttpWebResponse]) {
                $stream = $webResp.GetResponseStream()
                if ($null -ne $stream) {
                    $reader = New-Object System.IO.StreamReader($stream, [System.Text.Encoding]::UTF8)
                    $rawBody = $reader.ReadToEnd()
                    $reader.Close()
                }
            }
        } else {
            $transportError = $_.Exception.Message
        }
    }

    $parsed = $null
    if (-not [string]::IsNullOrWhiteSpace($rawBody)) {
        try {
            $parsed = $rawBody | ConvertFrom-Json
        } catch {
            $parsed = $null
        }
    }

    return [pscustomobject]@{
        StatusCode     = $statusCode
        RawBody        = $rawBody
        ParsedJson     = $parsed
        TransportError = $transportError
    }
}

function Get-M2ATestVerdict {
    param(
        [Parameter(Mandatory)]$TestCase,
        [Parameter(Mandatory)]$Response
    )

    $details = New-Object System.Collections.Generic.List[string]

    if ($null -ne $Response.TransportError) {
        $details.Add("Erreur reseau/transport : $($Response.TransportError)")
        return [pscustomobject]@{
            Verdict = "FAIL"
            Details = $details
        }
    }

    if ($Response.StatusCode -eq 404) {
        $isNotRegistered = ($Response.RawBody -match "not registered") -or ($Response.RawBody -match "webhook")
        if ($isNotRegistered) {
            $details.Add("HTTP 404 : Webhook non enregistre / ecoute expiree ou workflow inactif (ce n'est pas une erreur de routage interne).")
        } else {
            $details.Add("HTTP 404 : Endpoint introuvable.")
        }
        return [pscustomobject]@{
            Verdict = "WEBHOOK_NOT_REGISTERED"
            Details = $details
        }
    }

    if ($Response.StatusCode -ne $TestCase.ExpectedStatus) {
        $details.Add("Code HTTP attendu $($TestCase.ExpectedStatus), recu $($Response.StatusCode)")
    }

    if ($null -eq $Response.ParsedJson) {
        $details.Add("Corps de reponse non JSON : $($Response.RawBody)")
        return [pscustomobject]@{
            Verdict = "FAIL"
            Details = $details
        }
    }

    $json = $Response.ParsedJson
    foreach ($entry in $TestCase.ExpectedFields.GetEnumerator()) {
        $propName = $entry.Key
        $expectedVal = $entry.Value
        $hasProp = $json.PSObject.Properties.Name -contains $propName
        if (-not $hasProp) {
            $details.Add("Champ manquant dans la reponse JSON : '$propName'")
            continue
        }
        $actualVal = $json.$propName
        if ($actualVal -ne $expectedVal) {
            $details.Add("Champ '$propName' attendu '$expectedVal', recu '$actualVal'")
        }
    }

    $verdict = if ($details.Count -eq 0) { "PASS" } else { "FAIL" }
    return [pscustomobject]@{
        Verdict = $verdict
        Details = $details
    }
}

$testCases = New-Object System.Collections.Generic.List[object]

if ($AllCases -or $IncludeCreated) {
    $testCases.Add([pscustomobject]@{
        Name           = "action.created (exemple 05)"
        Payload        = Get-Content -Raw -Encoding UTF8 (Join-Path $ExamplesDir "05_action_created.json")
        ExpectedStatus = 200
        ExpectedRoute  = "Webhook -> Validate Required Fields (true) -> Route Event Type (action.created) -> Edit Fields - Created -> Simulated Audit Log -> Respond 200"
        ExpectedFields = @{
            status                  = "ok"
            event_type              = "action.created"
            action_id               = "demo-action-004"
            assignee                = "Sara"
            notification_template   = "action_assigned"
            severity                = "info"
            log_mode                = "simulation_only"
            simulated_dispatch      = $true
            email_sent              = $false
            human_decision_required = $true
        }
    })
}

if ($AllCases -or $IncludeSubmitted) {
    $testCases.Add([pscustomobject]@{
        Name           = "action.submitted (exemple 03)"
        Payload        = Get-Content -Raw -Encoding UTF8 (Join-Path $ExamplesDir "03_action_submitted.json")
        ExpectedStatus = 200
        ExpectedRoute  = "Webhook -> Validate Required Fields (true) -> Route Event Type (action.submitted) -> Edit Fields - Submitted -> Simulated Audit Log -> Respond 200"
        ExpectedFields = @{
            status                  = "ok"
            event_type              = "action.submitted"
            action_id               = "demo-action-003"
            assignee                = "Amine"
            notification_template   = "review_requested"
            severity                = "info"
            log_mode                = "simulation_only"
            simulated_dispatch      = $true
            email_sent              = $false
            human_decision_required = $true
        }
    })
}

$testCases.Add([pscustomobject]@{
    Name           = "action.approved (exemple 01)"
    Payload        = Get-Content -Raw -Encoding UTF8 (Join-Path $ExamplesDir "01_action_approved.json")
    ExpectedStatus = 200
    ExpectedRoute  = "Webhook -> Validate Required Fields (true) -> Route Event Type (action.approved) -> Edit Fields - Approved -> Simulated Audit Log -> Respond 200"
    ExpectedFields = @{
        status                  = "ok"
        event_type              = "action.approved"
        action_id               = "demo-action-001"
        assignee                = "Sara"
        notification_template   = "action_approved"
        severity                = "success"
        log_mode                = "simulation_only"
        simulated_dispatch      = $true
        email_sent              = $false
        human_decision_required = $true
    }
})

$testCases.Add([pscustomobject]@{
    Name           = "action.blocked (exemple 02)"
    Payload        = Get-Content -Raw -Encoding UTF8 (Join-Path $ExamplesDir "02_action_blocked.json")
    ExpectedStatus = 200
    ExpectedRoute  = "Webhook -> Validate Required Fields (true) -> Route Event Type (action.blocked) -> Edit Fields - Blocked -> Simulated Audit Log -> Respond 200"
    ExpectedFields = @{
        status                  = "ok"
        event_type              = "action.blocked"
        action_id               = "demo-action-002"
        assignee                = "Youssef"
        notification_template   = "escalation_alert"
        severity                = "warning"
        log_mode                = "simulation_only"
        simulated_dispatch      = $true
        email_sent              = $false
        human_decision_required = $true
    }
})

$testCases.Add([pscustomobject]@{
    Name           = "action.unknown (HTTP 400 attendu)"
    Payload        = '{"event_id":"demo-err-001","event_type":"action.unknown","action_id":"demo-action-999","assignee":"Sara"}'
    ExpectedStatus = 400
    ExpectedRoute  = "Webhook -> Validate Required Fields (true) -> Route Event Type (fallback extra) -> Build Unknown Event Error -> Respond 400 Unknown Event"
    ExpectedFields = @{
        status              = "error"
        error               = "UNSUPPORTED_EVENT_TYPE"
        received_event_type = "action.unknown"
    }
})

$testCases.Add([pscustomobject]@{
    Name           = "Champ assignee manquant (HTTP 400 attendu)"
    Payload        = '{"event_id":"demo-err-002","event_type":"action.created","action_id":"demo-action-999"}'
    ExpectedStatus = 400
    ExpectedRoute  = "Webhook -> Validate Required Fields (false) -> Build Validation Error -> Respond 400 Validation Error"
    ExpectedFields = @{
        status = "error"
        error  = "MISSING_REQUIRED_FIELDS"
    }
})

$modeLabel = if ($isTestUrl) { "TEST URL (ecoute 1 requete par clic)" } else { "PRODUCTION URL" }
$authLabel = if (-not [string]::IsNullOrEmpty($AuthToken)) { "Header '$HeaderName' fourni en memoire" } else { "Aucun header d'authentification" }

Write-Host "==================================================================" -ForegroundColor Cyan
Write-Host " MEETING2ACTION AI - Tests Webhook M2A_ACTION_EVENT" -ForegroundColor Cyan
Write-Host " URL  : $WebhookUrl" -ForegroundColor Cyan
Write-Host " Mode : $modeLabel" -ForegroundColor Cyan
Write-Host " Auth : $authLabel" -ForegroundColor Cyan
Write-Host " Cas  : $($testCases.Count)" -ForegroundColor Cyan
Write-Host "==================================================================" -ForegroundColor Cyan

if (-not $isTestUrl -and [string]::IsNullOrEmpty($AuthToken)) {
    Write-Host "ATTENTION : URL de production sans jeton Header Auth local (-AuthToken ou `$env:M2A_WEBHOOK_TOKEN)." -ForegroundColor Yellow
}

$results = New-Object System.Collections.Generic.List[object]
$index = 0

foreach ($tc in $testCases) {
    $index++
    Write-Host ""
    Write-Host "[$index/$($testCases.Count)] $($tc.Name)" -ForegroundColor White
    Write-Host "Route attendue : $($tc.ExpectedRoute)" -ForegroundColor DarkGray

    $promptMsg = if ($isTestUrl) {
        "Activez 'Listen for test event' / 'Execute workflow' dans n8n puis Entree pour envoyer (s=ignorer, q=quitter)"
    } else {
        "Confirmer l'envoi de cette requete vers l'endpoint configure ? Entree=envoyer (s=ignorer, q=quitter)"
    }

    $choice = Read-Host $promptMsg
    if ($choice -eq "q" -or $choice -eq "Q") {
        Write-Host "Arret demande par l'utilisatrice. Aucune requete supplementaire envoyee." -ForegroundColor Yellow
        break
    }
    if ($choice -eq "s" -or $choice -eq "S") {
        Write-Host "SKIPPED par l'utilisatrice." -ForegroundColor Yellow
        $results.Add([pscustomobject]@{
            Case     = $tc.Name
            Verdict  = "SKIPPED"
            HttpCode = "-"
            Template = "-"
            Detail   = "Ignore manuellement"
        })
        continue
    }

    $resp = Invoke-M2AWebhookRequest -Uri $WebhookUrl -JsonBody $tc.Payload -AuthHeaderName $HeaderName -AuthHeaderValue $AuthToken
    $evaluation = Get-M2ATestVerdict -TestCase $tc -Response $resp

    if ($null -ne $resp.StatusCode) {
        $codeColor = if ($resp.StatusCode -eq $tc.ExpectedStatus) { "Green" } elseif ($resp.StatusCode -eq 404) { "Yellow" } else { "Red" }
        Write-Host "HTTP recu : $($resp.StatusCode) (attendu : $($tc.ExpectedStatus))" -ForegroundColor $codeColor
    }

    if (-not [string]::IsNullOrWhiteSpace($resp.RawBody)) {
        Write-Host "Reponse JSON / brute :" -ForegroundColor DarkCyan
        if ($null -ne $resp.ParsedJson) {
            Write-Output ($resp.ParsedJson | ConvertTo-Json -Depth 10)
        } else {
            Write-Output $resp.RawBody
        }
    }

    $tpl = if ($null -ne $resp.ParsedJson -and ($resp.ParsedJson.PSObject.Properties.Name -contains "notification_template")) {
        $resp.ParsedJson.notification_template
    } elseif ($null -ne $resp.ParsedJson -and ($resp.ParsedJson.PSObject.Properties.Name -contains "error")) {
        $resp.ParsedJson.error
    } else {
        "-"
    }

    $verdictColor = switch ($evaluation.Verdict) {
        "PASS"                   { "Green" }
        "WEBHOOK_NOT_REGISTERED" { "Yellow" }
        default                  { "Red" }
    }
    Write-Host "Verdict : $($evaluation.Verdict)" -ForegroundColor $verdictColor
    foreach ($d in $evaluation.Details) {
        Write-Host "  - $d" -ForegroundColor $verdictColor
    }

    $results.Add([pscustomobject]@{
        Case     = $tc.Name
        Verdict  = $evaluation.Verdict
        HttpCode = if ($null -ne $resp.StatusCode) { $resp.StatusCode } else { "ERR" }
        Template = $tpl
        Detail   = ($evaluation.Details -join "; ")
    })
}

Write-Host ""
Write-Host "======================== RECAPITULATIF ========================" -ForegroundColor Cyan
$results | Format-Table -AutoSize
