param(
  [string]$BaseUrl = "http://127.0.0.1:8000",
  [string]$AdminUrl = "http://127.0.0.1:5173"
)

. "$PSScriptRoot\demo-lib.ps1"

$apiBase = Get-DemoApiBase -BaseUrl $BaseUrl
Test-DemoApiReady -ApiBase $apiBase
Assert-DemoMockMode -ApiBase $apiBase

$token = New-DemoToken
$messageId = "msg-demo-review-$token"
$response = Invoke-DemoPost -Uri "$apiBase/webhooks/messages" -Body (New-MockMessage -MessageId $messageId -Content (Get-ManualReviewPrompt))

Assert-Equal -Actual $response.lead.status -Expected "manual_review" -Message "Manual review demo should create a manual_review lead."
Assert-Equal -Actual $response.lead.review_reason -Expected "low_confidence" -Message "Manual review demo should set low_confidence."
Assert-Equal -Actual $response.bot_action.escalate -Expected $true -Message "Manual review demo should escalate."
Assert-EventTypePresent -ApiBase $apiBase -EventType "manual_review_queued" -SourceMessageId $messageId

Write-DemoSummary -Title "Manual Review Demo Passed" -Lines @(
  "Lead ID: $($response.lead.lead_id)",
  "Expected result: one lead enters manual_review with low_confidence.",
  "React admin ($AdminUrl): check Review Workbench and Recent Events.",
  "Console ($BaseUrl/console): the lead remains visible for operations follow-up."
)
