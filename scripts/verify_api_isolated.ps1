[CmdletBinding()]
param(
    [int]$TestPort = 8010
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $PSScriptRoot
$BackendDir = Join-Path $RepoRoot "backend"
$VerifyScript = Join-Path $BackendDir "scripts\verify_api.ps1"
$PythonCandidates = @(
    (Join-Path $RepoRoot ".venv\Scripts\python.exe"),
    (Join-Path $BackendDir ".venv\Scripts\python.exe")
)
$Python = $null
foreach ($Candidate in $PythonCandidates) {
    if (Test-Path $Candidate) {
        $Python = $Candidate
        break
    }
}
if ($null -eq $Python) {
    $PythonCommand = Get-Command python -ErrorAction SilentlyContinue
    if ($null -eq $PythonCommand) { throw "Aucun interpréteur Python trouvé." }
    $Python = $PythonCommand.Source
}

$PortProbe = New-Object System.Net.Sockets.TcpClient
$PortInUse = $false
try {
    $PortProbe.Connect("127.0.0.1", $TestPort)
    $PortInUse = $true
}
catch [System.Net.Sockets.SocketException] {
}
finally {
    $PortProbe.Dispose()
}
if ($PortInUse) {
    throw "Le port $TestPort est déjà utilisé. Aucun test n'a été envoyé à ce service."
}

$TempDb = Join-Path ([System.IO.Path]::GetTempPath()) ("m2a_verify_" + [Guid]::NewGuid().ToString("N") + ".db")
$BaseUri = "http://127.0.0.1:$TestPort"
$PreviousDatabaseUrl = $env:DATABASE_URL
$PreviousN8nWebhookUrl = $env:N8N_WEBHOOK_URL
$PreviousCorsOrigins = $env:CORS_ORIGINS
$Server = $null
$Verifier = $null
$ExitCode = 1

try {
    $env:DATABASE_URL = "sqlite:///" + ($TempDb -replace "\\", "/")
    $env:N8N_WEBHOOK_URL = ""
    $env:CORS_ORIGINS = "http://localhost:5173,http://127.0.0.1:5173"

    $Server = Start-Process -FilePath $Python `
        -ArgumentList @("-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "$TestPort") `
        -WorkingDirectory $BackendDir `
        -PassThru

    $Ready = $false
    for ($i = 0; $i -lt 40; $i++) {
        $Server.Refresh()
        if ($Server.HasExited) { throw "Le backend isolé s'est arrêté prématurément." }
        try {
            $Health = Invoke-WebRequest -Uri "$BaseUri/api/health" -UseBasicParsing -TimeoutSec 2 -ErrorAction Stop
            if ($Health.StatusCode -eq 200) {
                $Ready = $true
                break
            }
        }
        catch {
            Start-Sleep -Milliseconds 500
        }
    }
    if (-not $Ready) { throw "Le backend isolé n'a pas démarré sur $BaseUri." }

    $PowerShellExe = (Get-Process -Id $PID).Path
    $Verifier = Start-Process -FilePath $PowerShellExe `
        -ArgumentList @(
            "-NoProfile",
            "-ExecutionPolicy", "Bypass",
            "-File", $VerifyScript,
            "-BaseUri", $BaseUri,
            "-AllowWritesToTarget"
        ) `
        -WorkingDirectory $BackendDir `
        -PassThru -Wait -NoNewWindow
    $ExitCode = $Verifier.ExitCode
}
catch {
    [Console]::Error.WriteLine($_.Exception.Message)
    $ExitCode = 1
}
finally {
    if ($null -ne $Server) {
        $Server.Refresh()
        if (-not $Server.HasExited) {
            Stop-Process -Id $Server.Id -ErrorAction SilentlyContinue
        }
    }
    if (Test-Path $TempDb) {
        Write-Host "[INFO] Base SQLite isolée conservée : $TempDb"
    }
    if ($null -eq $PreviousDatabaseUrl) { Remove-Item Env:\DATABASE_URL -ErrorAction SilentlyContinue } else { $env:DATABASE_URL = $PreviousDatabaseUrl }
    if ($null -eq $PreviousN8nWebhookUrl) { Remove-Item Env:\N8N_WEBHOOK_URL -ErrorAction SilentlyContinue } else { $env:N8N_WEBHOOK_URL = $PreviousN8nWebhookUrl }
    if ($null -eq $PreviousCorsOrigins) { Remove-Item Env:\CORS_ORIGINS -ErrorAction SilentlyContinue } else { $env:CORS_ORIGINS = $PreviousCorsOrigins }
}

exit $ExitCode
