param(
  [string]$BaseUrl = "http://127.0.0.1:8000",
  [string]$AdminUrl = "http://127.0.0.1:5173"
)

. "$PSScriptRoot\demo-lib.ps1"

$apiBase = Get-DemoApiBase -BaseUrl $BaseUrl
Test-DemoApiReady -ApiBase $apiBase
Assert-DemoMockMode -ApiBase $apiBase

$token = New-DemoToken
$messageId = "msg-demo-lead-$token"
$response = Invoke-DemoPost -Uri "$apiBase/webhooks/messages" -Body (New-MockMessage -MessageId $messageId -Content "Need quote for server CPU 8380 qty 200 urgent")

Assert-Equal -Actual $response.lead.status -Expected "pending_assignment" -Message "Lead demo should create a pending_assignment lead."
Assert-Equal -Actual $response.bot_action.create_lead -Expected $true -Message "Lead demo should create a lead."
Assert-EventTypePresent -ApiBase $apiBase -EventType "lead_created" -SourceMessageId $messageId

$leadId = $response.lead.lead_id
$matches = (Invoke-DemoGet -Uri "$apiBase/leads/$leadId/matches").items
Assert-True -Condition ($matches.Count -ge 1) -Message "Lead demo should produce supplier matches."

Write-DemoSummary -Title "Create Lead Demo Passed" -Lines @(
  "Lead ID: $leadId",
  "Expected result: one pending_assignment lead plus supplier matches.",
  "React admin ($AdminUrl): check Lead Board, Match Workbench, and Recent Events.",
  "Console ($BaseUrl/console): the lead should appear in the lead pool."
)
