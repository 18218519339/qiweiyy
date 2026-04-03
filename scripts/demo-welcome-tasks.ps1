param(
  [string]$BaseUrl = "http://127.0.0.1:8000",
  [string]$AdminUrl = "http://127.0.0.1:5173"
)

. "$PSScriptRoot\demo-lib.ps1"

$apiBase = Get-DemoApiBase -BaseUrl $BaseUrl
Test-DemoApiReady -ApiBase $apiBase
Assert-DemoMockMode -ApiBase $apiBase

$token = New-DemoToken
$eventId = "evt-demo-member-$token"
$memberId = "member-demo-$token"

$response = Invoke-DemoPost -Uri "$apiBase/webhooks/member-events" -Body @{
  source = "mock-wecom"
  source_event_id = $eventId
  event_type = "member_joined"
  group_id = "group-cpu-east"
  member_id = $memberId
  member_name = "Demo Vendor"
  occurred_at = "2026-03-30T10:00:00Z"
  raw_payload = @{
    scene = "invite"
  }
}

Assert-Equal -Actual $response.scheduled_tasks -Expected 4 -Message "Welcome task demo should create four tasks."
Assert-EventTypePresent -ApiBase $apiBase -EventType "member_joined" -SourceMessageId $eventId

$tasks = (Invoke-DemoGet -Uri "$apiBase/bot-ops/welcome-tasks").items
$memberTasks = @($tasks | Where-Object { $_.member_id -eq $memberId })
Assert-Equal -Actual $memberTasks.Count -Expected 4 -Message "Welcome task demo should persist four tasks for the member."

Write-DemoSummary -Title "Welcome Tasks Demo Passed" -Lines @(
  "Member ID: $memberId",
  "Expected result: four pending golden-hour tasks are created.",
  "React admin ($AdminUrl): check Bot Ops > welcome tasks and Recent Events.",
  "Console ($BaseUrl/console): welcome task list should show four new tasks."
)
