param(
  [string]$BaseUrl = "http://127.0.0.1:8000",
  [string]$AdminUrl = "http://127.0.0.1:5173"
)

. "$PSScriptRoot\demo-lib.ps1"

$apiBase = Get-DemoApiBase -BaseUrl $BaseUrl
Test-DemoApiReady -ApiBase $apiBase
Assert-DemoMockMode -ApiBase $apiBase

$token = New-DemoToken
$messageId = "msg-demo-blacklist-$token"
$response = Invoke-DemoPost -Uri "$apiBase/webhooks/messages" -Body (New-MockMessage -MessageId $messageId -Content "GPU A100 spot stock, add wx:bad001 for deal")

Assert-True -Condition ($null -eq $response.lead) -Message "Blacklist demo should not create a lead."
Assert-Equal -Actual $response.bot_action.escalate -Expected $true -Message "Blacklist demo should escalate."
Assert-EventTypePresent -ApiBase $apiBase -EventType "blacklist_hit" -SourceMessageId $messageId

$blacklistHits = (Invoke-DemoGet -Uri "$apiBase/bot-ops/blacklist").items
$matchingHits = @($blacklistHits | Where-Object { $_.source_message_id -eq $messageId })
Assert-True -Condition ($matchingHits.Count -ge 1) -Message "Blacklist demo should create a blacklist hit record."

Write-DemoSummary -Title "Blacklist Demo Passed" -Lines @(
  "Message ID: $messageId",
  "Expected result: no lead is created; one blacklist hit is recorded.",
  "React admin ($AdminUrl): check Bot Ops > blacklist hits and Recent Events.",
  "Console ($BaseUrl/console): blacklist and overview counters should change."
)
