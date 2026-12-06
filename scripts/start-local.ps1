param(
    [ValidateSet('application', 'demo')]
    [string]$DataProfile = 'application',
    [ValidateSet('organizer', 'collaborator', 'viewer')]
    [string]$DemoRole = 'organizer'
)

$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $PSScriptRoot
$backendDir = Join-Path $root 'backend'
$frontendDir = Join-Path $root 'frontend'
$python = Join-Path $root '.venv\Scripts\python.exe'

if (-not (Test-Path $python)) {
    throw 'Backend dependencies are missing. Create .venv and install backend\requirements.txt first.'
}
if (-not (Test-Path (Join-Path $frontendDir 'node_modules'))) {
    throw 'Frontend dependencies are missing. Run npm ci from frontend\ first.'
}

foreach ($port in @(8000, 5173)) {
    $client = New-Object System.Net.Sockets.TcpClient
    try {
        $client.Connect('127.0.0.1', $port)
        throw "Port $port is already in use; existing processes were left untouched."
    }
    catch [System.Net.Sockets.SocketException] {
    }
    finally {
        $client.Dispose()
    }
}

$env:N8N_WEBHOOK_URL = ''
$databaseName = if ($DataProfile -eq 'demo') { 'meeting2action-demo.db' } else { 'meeting2action-app.db' }
$databasePath = (Join-Path $backendDir ('data\' + $databaseName)).Replace('\', '/')
$env:DATABASE_URL = "sqlite:///$databasePath"
$env:CORS_ORIGINS = 'http://localhost:5173,http://127.0.0.1:5173'
$env:VITE_API_BASE_URL = 'http://localhost:8000/api'
$env:VITE_USE_MOCK = 'false'
$env:VITE_DEMO_ROLE = $DemoRole

$backend = Start-Process -FilePath $python `
    -ArgumentList @('-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', '8000') `
    -WorkingDirectory $backendDir -PassThru
$frontend = Start-Process -FilePath $env:ComSpec `
    -ArgumentList @('/c', 'npm run dev -- --host 127.0.0.1 --port 5173') `
    -WorkingDirectory $frontendDir -PassThru

Write-Output "Backend PID $($backend.Id): http://127.0.0.1:8000"
Write-Output "Frontend PID $($frontend.Id): http://127.0.0.1:5173"
Write-Output "SQLite profile: $DataProfile ($databaseName)"
Write-Output "n8n is disabled; Vite uses the real API with X-Demo-Role: $DemoRole."
