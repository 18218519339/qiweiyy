param(
  [string]$BaseUrl = "http://127.0.0.1:8000",
  [string]$AdminUrl = "http://127.0.0.1:5173"
)

. "$PSScriptRoot\demo-lib.ps1"

$apiBase = Get-DemoApiBase -BaseUrl $BaseUrl
Test-DemoApiReady -ApiBase $apiBase
Assert-DemoMockMode -ApiBase $apiBase

$token = New-DemoToken
$messageId = "msg-demo-broadcast-$token"
$leadResponse = Invoke-DemoPost -Uri "$apiBase/webhooks/messages" -Body (New-MockMessage -MessageId $messageId -Content "Need quote for server CPU 8380 qty 200 urgent")
Assert-Equal -Actual $leadResponse.lead.status -Expected "pending_assignment" -Message "Broadcast demo first creates a normal lead."

$leadId = $leadResponse.lead.lead_id
$broadcast = Invoke-DemoPost -Uri "$apiBase/bot-ops/broadcasts" -Body @{
  lead_id = $leadId
  group_id = "group-cpu-east"
}

Assert-Equal -Actual $broadcast.lead_id -Expected $leadId -Message "Broadcast demo should reference the newly created lead."
Assert-Equal -Actual $broadcast.status -Expected "sent" -Message "Broadcast demo should send immediately for the default group."
Assert-EventTypePresent -ApiBase $apiBase -EventType "broadcast_created"
Assert-EventTypePresent -ApiBase $apiBase -EventType "broadcast_sent" -SourceMessageId $broadcast.task_id

$broadcasts = (Invoke-DemoGet -Uri "$apiBase/bot-ops/broadcasts").items
$matchingBroadcasts = @($broadcasts | Where-Object { $_.task_id -eq $broadcast.task_id })
Assert-True -Condition ($matchingBroadcasts.Count -ge 1) -Message "Broadcast demo should persist the broadcast record."

Write-DemoSummary -Title "Broadcast Demo Passed" -Lines @(
  "Lead ID: $leadId",
  "Broadcast task: $($broadcast.task_id)",
  "Expected result: a Markdown broadcast record is created and marked sent.",
  "React admin ($AdminUrl): check Bot Ops > broadcast records and Recent Events.",
  "Console ($BaseUrl/console): broadcast record should be visible immediately."
)
