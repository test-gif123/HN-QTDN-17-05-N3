$ErrorActionPreference = "Stop"

$wslIp = (wsl hostname -I).Trim().Split(" ")[0]
if (-not $wslIp) {
    throw "Khong lay duoc IP Ubuntu/WSL. Hay dam bao Ubuntu dang chay."
}

netsh interface portproxy delete v4tov4 listenaddress=127.0.0.1 listenport=7000 2>$null | Out-Null
netsh interface portproxy add v4tov4 listenaddress=127.0.0.1 listenport=7000 connectaddress=$wslIp connectport=7000

Write-Host "Da forward http://127.0.0.1:7000 -> http://$wslIp:7000"
Write-Host "Hay mo: http://127.0.0.1:7000/web"
