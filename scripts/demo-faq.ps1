param(
  [string]$BaseUrl = "http://127.0.0.1:8000",
  [string]$AdminUrl = "http://127.0.0.1:5173"
)

. "$PSScriptRoot\demo-lib.ps1"

$apiBase = Get-DemoApiBase -BaseUrl $BaseUrl
Test-DemoApiReady -ApiBase $apiBase
Assert-DemoMockMode -ApiBase $apiBase

$token = New-DemoToken
$messageId = "msg-demo-faq-$token"
$response = Invoke-DemoPost -Uri "$apiBase/webhooks/messages" -Body (New-MockMessage -MessageId $messageId -Content "FAQ pricing")

Assert-True -Condition ($null -eq $response.lead) -Message "FAQ demo should not create a lead."
Assert-Equal -Actual $response.bot_action.create_lead -Expected $false -Message "FAQ demo should keep create_lead=false."
Assert-EventTypePresent -ApiBase $apiBase -EventType "faq_replied" -SourceMessageId $messageId

Write-DemoSummary -Title "FAQ Demo Passed" -Lines @(
  "Message ID: $messageId",
  "Expected result: no lead is created, FAQ reply is returned.",
  "React admin ($AdminUrl): check Recent Events for faq_replied.",
  "Console ($BaseUrl/console): gateway mode stays mock; no new lead is added for this message."
)
