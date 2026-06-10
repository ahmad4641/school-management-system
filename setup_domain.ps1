$ErrorActionPreference = "Stop"

$domain = "eduschool.test"
$ip = "127.0.0.1"
$hostsPath = Join-Path $env:SystemRoot "System32\drivers\etc\hosts"
$entry = "$ip $domain"

$content = Get-Content -LiteralPath $hostsPath -ErrorAction Stop
$hasEntry = $content | Where-Object { $_ -match "^\s*$([regex]::Escape($ip))\s+$([regex]::Escape($domain))(\s|$)" }

if (-not $hasEntry) {
    Add-Content -LiteralPath $hostsPath -Value ""
    Add-Content -LiteralPath $hostsPath -Value "# EduCore SMS local school domain"
    Add-Content -LiteralPath $hostsPath -Value $entry
}

ipconfig /flushdns | Out-Null

Write-Host ""
Write-Host "Domain ready:"
Write-Host "http://eduschool.test:8080/index.html"
