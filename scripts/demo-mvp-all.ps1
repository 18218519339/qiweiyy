param(
  [string]$BaseUrl = "http://127.0.0.1:8000",
  [string]$AdminUrl = "http://127.0.0.1:5173"
)

$ErrorActionPreference = "Stop"

$scripts = @(
  "demo-faq.ps1",
  "demo-create-lead.ps1",
  "demo-manual-review.ps1",
  "demo-blacklist-hit.ps1",
  "demo-welcome-tasks.ps1",
  "demo-broadcast.ps1"
)

foreach ($scriptName in $scripts) {
  Write-Host ""
  Write-Host "Running $scriptName ..."
  & (Join-Path $PSScriptRoot $scriptName) -BaseUrl $BaseUrl -AdminUrl $AdminUrl
}

Write-Host ""
Write-Host "All MVP demo scripts completed successfully."
