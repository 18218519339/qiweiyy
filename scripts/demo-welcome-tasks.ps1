param(
  [string]$BaseUrl = "http://127.0.0.1:8000",
  [string]$AdminUrl = "http://127.0.0.1:5173"
)

. "$PSScriptRoot\demo-lib.ps1"

$apiBase = Get-DemoApiBase -BaseUrl $BaseUrl
Test-DemoApiReady -ApiBase $apiBase
Assert-DemoMockMode -ApiBase $apiBase

$baselineWelcomeTasks = @((Invoke-DemoGet -Uri "$apiBase/bot-ops/welcome-tasks").items).Count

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

Assert-Equal -Actual $response.scheduled_tasks -Expected 0 -Message "Group welcome demo should no longer create welcome tasks."
Assert-Equal -Actual $response.reason -Expected "group_welcome_disabled" -Message "Group welcome demo should explicitly report that group welcome is disabled."
Assert-EventTypePresent -ApiBase $apiBase -EventType "ignored_group_welcome_disabled" -SourceMessageId $eventId

$tasks = (Invoke-DemoGet -Uri "$apiBase/bot-ops/welcome-tasks").items
Assert-Equal -Actual @($tasks).Count -Expected $baselineWelcomeTasks -Message "Mock member event should not create customer welcome tasks."

Write-DemoSummary -Title "Welcome Flow Demo Passed" -Lines @(
  "Member ID: $memberId",
  "Expected result: group welcome remains disabled and no new welcome task is created in mock mode.",
  "React admin ($AdminUrl): check Bot Ops > 客户欢迎任务 and Recent Events.",
  "Console ($BaseUrl/console): welcome task list should stay unchanged, and events should show ignored_group_welcome_disabled.",
  "If you need to verify private customer welcome, switch to wecom_direct and test add_external_contact callback delivery."
)
