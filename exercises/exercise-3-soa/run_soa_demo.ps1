# Starts both independent SOA services (Python & JavaScript/Node.js),
# runs end-to-end REST calls between them, and stops both processes cleanly.

$ErrorActionPreference = "Stop"

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$pythonScript = Join-Path $scriptDir "catalog_service_python\server.py"
$nodeScript = Join-Path $scriptDir "order_service_js\server.js"

$pyProc = Start-Process -FilePath "python" -ArgumentList "`"$pythonScript`" 8001" -PassThru -NoNewWindow
$jsProc = Start-Process -FilePath "node" -ArgumentList "`"$nodeScript`" 8002" -PassThru -NoNewWindow

try {
    Start-Sleep -Seconds 2

    Write-Host "=== Exercise 3: SOA Demo (Python + JavaScript) ==="
    $catHealth = Invoke-RestMethod -Uri "http://127.0.0.1:8001/health" -Method Get
    $ordHealth = Invoke-RestMethod -Uri "http://127.0.0.1:8002/health" -Method Get
    Write-Host "Catalog Health :" ($catHealth | ConvertTo-Json -Compress)
    Write-Host "Order Health   :" ($ordHealth | ConvertTo-Json -Compress)

    $products = Invoke-RestMethod -Uri "http://127.0.0.1:8001/products" -Method Get
    Write-Host "Products       :" ($products | ConvertTo-Json -Compress)

    $orderPayload = @{ productId = 1; quantity = 2 } | ConvertTo-Json
    $createdOrder = Invoke-RestMethod -Uri "http://127.0.0.1:8002/orders" -Method Post -ContentType "application/json" -Body $orderPayload
    Write-Host "Created Order  :" ($createdOrder | ConvertTo-Json -Compress)

    $allOrders = Invoke-RestMethod -Uri "http://127.0.0.1:8002/orders" -Method Get
    Write-Host "All Orders     :" ($allOrders | ConvertTo-Json -Compress)
}
finally {
    if ($pyProc -and -not $pyProc.HasExited) { Stop-Process -Id $pyProc.Id -Force }
    if ($jsProc -and -not $jsProc.HasExited) { Stop-Process -Id $jsProc.Id -Force }
}
