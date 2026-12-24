$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$Port = 8000
$Url = "http://127.0.0.1:$Port"
$TempDb = Join-Path $ScriptDir "demo_temp.db"

if (Test-Path $TempDb) { Remove-Item $TempDb -Force }

$env:LIBRARY_DB_PATH = $TempDb
$env:LIBRARY_SERVICE_URL = $Url

$proc = Start-Process -FilePath "python" `
    -ArgumentList "-m", "uvicorn", "library_service:app", "--host", "127.0.0.1", "--port", "$Port" `
    -WorkingDirectory $ScriptDir `
    -PassThru `
    -NoNewWindow

try {
    $ready = $false
    for ($i = 0; $i -lt 30; $i++) {
        try {
            $resp = Invoke-RestMethod -Uri "$Url/health" -TimeoutSec 2
            if ($resp.status -eq "ok") {
                $ready = $true
                break
            }
        } catch {
            Start-Sleep -Milliseconds 300
        }
    }

    if (-not $ready) {
        throw "Library service did not become healthy in time."
    }

    Write-Host "`nRunning black-box test suite against $Url ...`n"
    python (Join-Path $ScriptDir "test_client.py")
}
finally {
    if ($proc -and -not $proc.HasExited) {
        Stop-Process -Id $proc.Id -Force
        Start-Sleep -Milliseconds 300
    }
    if (Test-Path $TempDb) { Remove-Item $TempDb -Force }
}
