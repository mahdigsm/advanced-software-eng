# Registers the built .NET 8 COM host in HKCU (no Administrator rights required)
# and invokes it from PowerShell via New-Object -ComObject.

$ErrorActionPreference = "Stop"

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$comHostPath = Join-Path $scriptDir "ComCalculator\bin\Debug\net8.0-windows\ComCalculator.comhost.dll"

if (-not (Test-Path $comHostPath)) {
    throw "COM host DLL not found at $comHostPath. Run 'dotnet build' first."
}

$clsid = "{B2C3D4E5-F6A7-4890-BCDE-444455556666}"
$progId = "AdvancedSE.ComCalculator"

# Register ProgID -> CLSID in HKCU\Software\Classes
New-Item -Path "HKCU:\Software\Classes\$progId\CLSID" -Force | Out-Null
Set-ItemProperty -Path "HKCU:\Software\Classes\$progId" -Name "(Default)" -Value "AdvancedSE COM Calculator Component"
Set-ItemProperty -Path "HKCU:\Software\Classes\$progId\CLSID" -Name "(Default)" -Value $clsid

# Register CLSID -> InprocServer32 in HKCU\Software\Classes
New-Item -Path "HKCU:\Software\Classes\CLSID\$clsid\InprocServer32" -Force | Out-Null
Set-ItemProperty -Path "HKCU:\Software\Classes\CLSID\$clsid" -Name "(Default)" -Value "AdvancedSE COM Calculator Component"
Set-ItemProperty -Path "HKCU:\Software\Classes\CLSID\$clsid\InprocServer32" -Name "(Default)" -Value $comHostPath
Set-ItemProperty -Path "HKCU:\Software\Classes\CLSID\$clsid\InprocServer32" -Name "ThreadingModel" -Value "Both"

New-Item -Path "HKCU:\Software\Classes\CLSID\$clsid\ProgID" -Force | Out-Null
Set-ItemProperty -Path "HKCU:\Software\Classes\CLSID\$clsid\ProgID" -Name "(Default)" -Value $progId

$vbsClient = Join-Path $scriptDir "client.vbs"
cscript.exe //Nologo $vbsClient
