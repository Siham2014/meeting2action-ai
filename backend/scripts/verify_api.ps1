# Verification reelle de l'API MEETING2ACTION (PowerShell 5.1 compatible)
# Fichier volontairement ASCII : PowerShell 5.1 lit les fichiers UTF-8 sans BOM
# comme de l'ANSI, ce qui corromprait les litteraux non ASCII.
#
# Usage :
#   .\scripts\verify_api_isolated.ps1
#   Une cible partagée est possible uniquement avec -BaseUri et -AllowWritesToTarget.
param(
    [string]$BaseUri = "",
    [switch]$AllowWritesToTarget
)

if ([string]::IsNullOrWhiteSpace($BaseUri) -or -not $AllowWritesToTarget) {
    throw "Ce contrôle crée des données. Utilisez scripts\verify_api_isolated.ps1 ; une cible partagée exige -BaseUri et -AllowWritesToTarget."
}

$base = $BaseUri
$backend = Split-Path $PSScriptRoot -Parent
$script:failures = 0

function Check([string]$label, [bool]$cond, [string]$detail) {
    if ($cond) { Write-Output ("[OK]   " + $label + " :: " + $detail) }
    else { Write-Output ("[FAIL] " + $label + " :: " + $detail); $script:failures++ }
}

function CallApi([string]$method, [string]$path, $bodyObj, [hashtable]$headers) {
    $uri = $base + $path
    $h = @{}
    if ($headers) { foreach ($k in $headers.Keys) { $h[$k] = $headers[$k] } }
    $bytes = $null
    $contentType = $null
    if ($null -ne $bodyObj) {
        $json = $bodyObj | ConvertTo-Json -Depth 6
        $bytes = [System.Text.Encoding]::UTF8.GetBytes($json)
        $contentType = "application/json; charset=utf-8"
    }
    try {
        $resp = Invoke-WebRequest -Uri $uri -Method $method -Headers $h -Body $bytes `
            -ContentType $contentType -UseBasicParsing -ErrorAction Stop
        # Decodage UTF-8 explicite : PowerShell 5.1 decode en Latin-1 sans charset.
        $text = ""
        $rawBytes = @()
        try {
            $rawBytes = $resp.RawContentStream.ToArray()
            $text = [System.Text.Encoding]::UTF8.GetString($rawBytes)
        }
        catch { $text = $resp.Content; $rawBytes = [System.Text.Encoding]::UTF8.GetBytes($text) }
        $parsed = $null
        try { $parsed = $text | ConvertFrom-Json } catch { $parsed = $text }
        return @{ status = [int]$resp.StatusCode; body = $parsed; raw = $text; bytes = $rawBytes }
    } catch {
        $status = 0; $raw = ""
        if ($_.Exception.Response) {
            $status = [int]$_.Exception.Response.StatusCode
            try {
                $stream = $_.Exception.Response.GetResponseStream()
                $stream.Position = 0
                $reader = New-Object System.IO.StreamReader($stream, [System.Text.Encoding]::UTF8)
                $raw = $reader.ReadToEnd()
            } catch { $raw = "" }
        }
        $parsed = $null
        if ($raw) { try { $parsed = $raw | ConvertFrom-Json } catch { $parsed = $null } }
        return @{ status = $status; body = $parsed; raw = $raw }
    }
}

function Has-Utf8Accent([byte[]]$bytes) {
    # Recherche d'un octet de lead UTF-8 0xC3 suivi d'un octet de continuation.
    for ($i = 0; $i -lt ($bytes.Length - 1); $i++) {
        if (($bytes[$i] -eq 0xC3) -and (($bytes[$i + 1] -band 0xC0) -eq 0x80)) { return $true }
    }
    return $false
}

# 0. Attente du demarrage du serveur
$up = $false
for ($i = 0; $i -lt 40; $i++) {
    try {
        $r = Invoke-WebRequest -Uri "$base/api/health" -UseBasicParsing -TimeoutSec 2 -ErrorAction Stop
        if ($r.StatusCode -eq 200) { $up = $true; break }
    } catch { Start-Sleep -Milliseconds 500 }
}
if (-not $up) { Write-Output "[FAIL] serveur non demarre sur $base"; exit 1 }

# 1. Sante
$health = CallApi GET "/api/health"
Check "GET /api/health" ($health.status -eq 200 -and $health.body.status -eq "ok") ("status=" + $health.status)

# 2. Documentation OpenAPI
$docs = CallApi GET "/docs"
$spec = CallApi GET "/openapi.json"
$routeCount = 0
if ($spec.body -isnot [string]) { $routeCount = ($spec.body.paths.PSObject.Properties | Measure-Object).Count }
Check "GET /docs + openapi.json" ($docs.status -eq 200 -and $spec.status -eq 200 -and $routeCount -ge 13 -and $docs.raw -match "swagger") ("routes=" + $routeCount)

# 3. Creation de reunion (corps UTF-8 explicite)
$transcript = [System.IO.File]::ReadAllText((Join-Path $backend "demo\transcription_demo.txt"), [System.Text.Encoding]::UTF8)
$meetingBody = @{
    title        = "Verification API - reunion 15 minutes"
    transcript   = $transcript
    participants = @("Sara", "Youssef", "Amine")
}
$created = CallApi POST "/api/meetings" $meetingBody
Check "POST /api/meetings" ($created.status -eq 200 -and $created.body.id) ("id=" + $created.body.id + " title=" + $created.body.title)
$meetingId = $created.body.id

# 4. Listing et detail
$list = CallApi GET "/api/meetings"
Check "GET /api/meetings" ($list.status -eq 200 -and $list.body.items.Count -ge 1) ("items=" + $list.body.items.Count)
$detail = CallApi GET "/api/meetings/$meetingId"
Check "GET /api/meetings/{id}" ($detail.status -eq 200 -and $detail.body.transcript.Length -gt 0) ("proposals=" + $detail.body.proposals.Count)
Check "transcription renvoyee en UTF-8" (Has-Utf8Accent $detail.bytes) "octets d'accent presents dans la reponse"

# 5. Extraction deterministe
$extract = CallApi POST "/api/meetings/$meetingId/extract"
Check "POST .../extract" ($extract.status -eq 200 -and $extract.body.proposals.Count -eq 4) ("proposals=" + $extract.body.proposals.Count)
foreach ($p in $extract.body.proposals) {
    $a = if ($p.assignee) { $p.assignee } else { "-" }
    $d = if ($p.due_date) { $p.due_date } else { "-" }
    $c = if ($p.needs_clarification) { "OUI" } else { "non" }
    Write-Output ("       * " + $p.text + " | responsable=" + $a + " | echeance=" + $d + " | a clarifier=" + $c)
}
$secondExtract = CallApi POST "/api/meetings/$meetingId/extract"
Check "extract idempotent" ($secondExtract.body.proposals.Count -eq 4 -and $secondExtract.body.proposals[0].id -eq $extract.body.proposals[0].id) "memes propositions"
$clarifier = 0
foreach ($p in $extract.body.proposals) { if ($p.needs_clarification) { $clarifier++ } }
Check "2 propositions a clarifier" ($clarifier -eq 2) ("nb=" + $clarifier)

# 6. Approbation explicite -> action TODO
$approve = CallApi POST ("/api/proposals/" + $extract.body.proposals[0].id + "/approve") @{ reviewer = "Amine"; assignee = $null; due_date = $null }
Check "POST .../approve" ($approve.status -eq 200 -and $approve.body.status -eq "TODO") ("action=" + $approve.body.id + " status=" + $approve.body.status + " assignee=" + $approve.body.assignee)
$actionId = $approve.body.id

# 7. Refus d'une proposition
$reject = CallApi POST ("/api/proposals/" + $extract.body.proposals[2].id + "/reject") @{ reviewer = "Amine"; reason = "Responsable ambigu" }
Check "POST .../reject" ($reject.status -eq 200 -and $reject.body.status -eq "REJECTED") ("status=" + $reject.body.status)

# 8. Transitions
$st1 = CallApi PATCH "/api/actions/$actionId/status" @{ actor = "Sara"; status = "IN_PROGRESS"; comment = "Demarrage" }
Check "TODO -> IN_PROGRESS" ($st1.status -eq 200 -and $st1.body.status -eq "IN_PROGRESS") ("status=" + $st1.body.status)

$stBad = CallApi PATCH "/api/actions/$actionId/status" @{ actor = "Sara"; status = "APPROVED"; comment = $null }
Check "transition interdite -> 409" ($stBad.status -eq 409) ("status=" + $stBad.status + " detail=" + $stBad.body.detail)

# 9. Soumission
$sub = CallApi POST "/api/actions/$actionId/submit" @{ actor = "Sara"; proof_link = "https://preuve.example.test/lot-1"; comment = "Maquettes en ligne" }
Check "submit -> IN_REVIEW" ($sub.status -eq 200 -and $sub.body.status -eq "IN_REVIEW") ("status=" + $sub.body.status)

# 10. Rejet pour correction
$revNoComment = CallApi POST "/api/actions/$actionId/review" @{ reviewer = "Amine"; decision = "request_changes"; comment = $null }
Check "request_changes sans commentaire -> 422" ($revNoComment.status -eq 422) ("status=" + $revNoComment.status)

$revChanges = CallApi POST "/api/actions/$actionId/review" @{ reviewer = "Amine"; decision = "request_changes"; comment = "Ajouter la vue mobile" }
Check "request_changes -> IN_PROGRESS" ($revChanges.status -eq 200 -and $revChanges.body.status -eq "IN_PROGRESS") ("status=" + $revChanges.body.status)

$sub2 = CallApi POST "/api/actions/$actionId/submit" @{ actor = "Sara"; proof_link = "https://preuve.example.test/lot-1"; comment = "Corrige" }
Check "resoumission" ($sub2.status -eq 200 -and $sub2.body.status -eq "IN_REVIEW") ("status=" + $sub2.body.status)

# 11. Approbation finale
$revOk = CallApi POST "/api/actions/$actionId/review" @{ reviewer = "Amine"; decision = "approve"; comment = "Conforme" }
Check "approve -> APPROVED" ($revOk.status -eq 200 -and $revOk.body.status -eq "APPROVED") ("status=" + $revOk.body.status)

$terminal = CallApi PATCH "/api/actions/$actionId/status" @{ actor = "Sara"; status = "IN_PROGRESS"; comment = $null }
Check "APPROVED terminal -> 409" ($terminal.status -eq 409 -and $terminal.body.detail -match "terminal") ("status=" + $terminal.status)

# 12. Historique
$hist = CallApi GET "/api/actions/$actionId/history"
$types = @($hist.body.items | ForEach-Object { $_.event_type }) -join " > "
Check "GET .../history" ($hist.status -eq 200 -and $hist.body.items.Count -eq 6) ("events=" + $hist.body.items.Count + " :: " + $types)
$tsOk = $true
foreach ($e in $hist.body.items) { if ($e.timestamp -notmatch "Z$|\+00:00$") { $tsOk = $false } }
Check "horodatages normalises UTC" $tsOk ("premier=" + $hist.body.items[0].timestamp)

$globalHist = CallApi GET "/api/history?meeting_id=$meetingId"
Check "GET /api/history" ($globalHist.status -eq 200 -and $globalHist.body.items.Count -ge 8) ("events=" + $globalHist.body.items.Count)

# 13. Tableau de bord
$dash = CallApi GET "/api/dashboard"
Check "GET /api/dashboard" ($dash.status -eq 200) ("total=" + $dash.body.total_actions + " in_review=" + $dash.body.in_review + " blocked=" + $dash.body.blocked + " approved=" + $dash.body.approved + " overdue=" + $dash.body.overdue)

# 14. Roles du mode demonstration
$viewerCreate = CallApi POST "/api/meetings" $meetingBody @{ "X-Demo-Role" = "viewer" }
Check "viewer ne cree pas -> 403" ($viewerCreate.status -eq 403) ("status=" + $viewerCreate.status)
$badRole = CallApi GET "/api/meetings" $null @{ "X-Demo-Role" = "root" }
Check "role inconnu -> 400" ($badRole.status -eq 400) ("detail=" + $badRole.body.detail)

# 15. Erreurs d'entree
$badDate = CallApi PATCH ("/api/proposals/" + $extract.body.proposals[1].id) @{ due_date = "hier" }
Check "date invalide -> 422" ($badDate.status -eq 422) ("detail=" + $badDate.body.detail)
$notFound = CallApi GET "/api/meetings/00000000-0000-0000-0000-000000000000"
Check "404 avec detail" ($notFound.status -eq 404 -and $notFound.body.detail) ("detail=" + $notFound.body.detail)

Write-Output ""
if ($script:failures -eq 0) { Write-Output "RESULTAT: toutes les verifications HTTP sont OK"; exit 0 }
Write-Output ("RESULTAT: " + $script:failures + " echec(s)"); exit 1
