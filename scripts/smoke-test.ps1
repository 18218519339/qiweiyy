param(
  [string]$BaseUrl = "http://127.0.0.1:8000"
)

$apiBase = "$BaseUrl/api/v1"

function Assert-Equal {
  param(
    [Parameter(Mandatory = $true)]$Actual,
    [Parameter(Mandatory = $true)]$Expected,
    [Parameter(Mandatory = $true)][string]$Message
  )

  if ($Actual -ne $Expected) {
    throw "$Message`nExpected: $Expected`nActual: $Actual"
  }
}

function Assert-True {
  param(
    [Parameter(Mandatory = $true)][bool]$Condition,
    [Parameter(Mandatory = $true)][string]$Message
  )

  if (-not $Condition) {
    throw $Message
  }
}

function Invoke-JsonGet {
  param(
    [Parameter(Mandatory = $true)][string]$Uri
  )

  return Invoke-RestMethod -Uri $Uri -Method Get
}

function Invoke-JsonPost {
  param(
    [Parameter(Mandatory = $true)][string]$Uri,
    [Parameter(Mandatory = $true)]$Body
  )

  $json = $Body | ConvertTo-Json -Depth 8
  $utf8Body = [System.Text.Encoding]::UTF8.GetBytes($json)
  return Invoke-RestMethod -Uri $Uri -Method Post -ContentType "application/json; charset=utf-8" -Body $utf8Body
}

function New-MockMessage {
  param(
    [Parameter(Mandatory = $true)][string]$MessageId,
    [Parameter(Mandatory = $true)][string]$Content
  )

  return @{
    source = "mock-webhook"
    source_message_id = $MessageId
    sender_id = "sender-$MessageId"
    sender_name = "Smoke Tester"
    chat_id = "chat-smoke-001"
    chat_type = "customer_group"
    content = $Content
    sent_at = "2026-03-30T10:00:00Z"
    raw_payload = @{
      text = $Content
    }
  }
}

try {
  Invoke-JsonGet -Uri "$apiBase/health" | Out-Null
}
catch {
  throw "API is not ready at $apiBase. Start the backend first, then retry smoke-test.ps1."
}

$systemConfig = Invoke-JsonGet -Uri "$apiBase/system/config"
Assert-Equal -Actual $systemConfig.im_gateway_mode -Expected "mock" -Message "Smoke test expects the API to run in mock mode."
Assert-Equal -Actual $systemConfig.openclaw_enabled -Expected $false -Message "Smoke test expects OpenClaw integration to stay disabled."

$baselineLeads = @((Invoke-JsonGet -Uri "$apiBase/leads").items).Count
$baselineBlacklistHits = @((Invoke-JsonGet -Uri "$apiBase/bot-ops/blacklist").items).Count
$baselineWelcomeTasks = @((Invoke-JsonGet -Uri "$apiBase/bot-ops/welcome-tasks").items).Count
$baselineBroadcasts = @((Invoke-JsonGet -Uri "$apiBase/bot-ops/broadcasts").items).Count

$runToken = [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds().ToString()
$faqMessageId = "msg-smoke-faq-$runToken"
$leadMessageId = "msg-smoke-lead-$runToken"
$reviewMessageId = "msg-smoke-review-$runToken"
$blacklistMessageId = "msg-smoke-blacklist-$runToken"
$memberEventId = "evt-smoke-member-$runToken"
$memberId = "member-smoke-$runToken"

$faqPrompt = "FAQ pricing"
$manualReviewPrompt = -join ([char[]](0x53C2, 0x8003, 0x4E00, 0x4E0B))

$faqResponse = Invoke-JsonPost -Uri "$apiBase/webhooks/messages" -Body (New-MockMessage -MessageId $faqMessageId -Content $faqPrompt)
Assert-True -Condition ($null -eq $faqResponse.lead) -Message "FAQ flow should not create a lead."
Assert-Equal -Actual $faqResponse.bot_action.create_lead -Expected $false -Message "FAQ flow should not mark create_lead."

$leadResponse = Invoke-JsonPost -Uri "$apiBase/webhooks/messages" -Body (New-MockMessage -MessageId $leadMessageId -Content "Need quote for server CPU 8380 qty 200 urgent")
Assert-Equal -Actual $leadResponse.lead.status -Expected "pending_assignment" -Message "High-intent mock message should create a pending assignment lead."
$primaryLeadId = $leadResponse.lead.lead_id

$manualReviewResponse = Invoke-JsonPost -Uri "$apiBase/webhooks/messages" -Body (New-MockMessage -MessageId $reviewMessageId -Content $manualReviewPrompt)
Assert-Equal -Actual $manualReviewResponse.lead.status -Expected "manual_review" -Message "Low-confidence mock message should enter manual review."
$manualReviewLeadId = $manualReviewResponse.lead.lead_id

$blacklistResponse = Invoke-JsonPost -Uri "$apiBase/webhooks/messages" -Body (New-MockMessage -MessageId $blacklistMessageId -Content "GPU A100 spot stock, add wx:bad001 for deal")
Assert-True -Condition ($null -eq $blacklistResponse.lead) -Message "Blacklist hit should not create a lead."
Assert-Equal -Actual $blacklistResponse.bot_action.escalate -Expected $true -Message "Blacklist hit should escalate."

$memberJoinResponse = Invoke-JsonPost -Uri "$apiBase/webhooks/member-events" -Body @{
  source = "mock-wecom"
  source_event_id = $memberEventId
  event_type = "member_joined"
  group_id = "group-cpu-east"
  member_id = $memberId
  member_name = "Mock Vendor"
  occurred_at = "2026-03-30T10:00:00Z"
  raw_payload = @{
    scene = "invite"
  }
}
Assert-Equal -Actual $memberJoinResponse.scheduled_tasks -Expected 0 -Message "Member join flow should no longer create welcome tasks."
Assert-Equal -Actual $memberJoinResponse.reason -Expected "group_welcome_disabled" -Message "Member join flow should report that group welcome is disabled."

$publicDirectory = Invoke-JsonGet -Uri "$apiBase/public/group-directory"
Assert-True -Condition (@($publicDirectory.items).Count -ge 1) -Message "Public group directory should expose enabled entries."

$broadcastResponse = Invoke-JsonPost -Uri "$apiBase/bot-ops/broadcasts" -Body @{
  lead_id = $primaryLeadId
  group_id = "group-cpu-east"
  scheduled_at = "2026-03-30T10:31:00Z"
}
Assert-Equal -Actual $broadcastResponse.lead_id -Expected $primaryLeadId -Message "Broadcast flow should reference the created lead."
Assert-Equal -Actual $broadcastResponse.status -Expected "queued" -Message "Scheduled broadcast should stay queued before the scheduler runs."

$schedulerResponse = Invoke-JsonPost -Uri "$apiBase/bot-ops/scheduler/run-due" -Body @{
  run_at = "2026-03-30T10:31:00Z"
}
Assert-Equal -Actual $schedulerResponse.triggered_count -Expected 1 -Message "Scheduler should deliver the queued broadcast."

$leads = Invoke-JsonGet -Uri "$apiBase/leads"
$events = Invoke-JsonGet -Uri "$apiBase/events"
$blacklistHits = Invoke-JsonGet -Uri "$apiBase/bot-ops/blacklist"
$welcomeTasks = Invoke-JsonGet -Uri "$apiBase/bot-ops/welcome-tasks"
$broadcasts = Invoke-JsonGet -Uri "$apiBase/bot-ops/broadcasts"
$overview = Invoke-JsonGet -Uri "$apiBase/bot-ops/overview"

$leadIds = @($leads.items | ForEach-Object { $_.lead_id })
Assert-True -Condition ($leadIds -contains $primaryLeadId) -Message "Lead list should expose the created high-intent lead."
Assert-True -Condition ($leadIds -contains $manualReviewLeadId) -Message "Lead list should expose the created manual-review lead."
Assert-True -Condition (@($leads.items).Count -ge ($baselineLeads + 2)) -Message "Lead list should grow by at least two records for this smoke run."

Assert-True -Condition (@($blacklistHits.items).Count -ge ($baselineBlacklistHits + 1)) -Message "Blacklist hit list should grow after the blacklist scenario."
Assert-True -Condition ((@($blacklistHits.items | ForEach-Object { $_.source_message_id }) -contains $blacklistMessageId)) -Message "Blacklist hit list should include the smoke-test message."

Assert-Equal -Actual @($welcomeTasks.items).Count -Expected $baselineWelcomeTasks -Message "Mock member event should not create customer welcome tasks."

Assert-True -Condition (@($broadcasts.items).Count -ge ($baselineBroadcasts + 1)) -Message "Broadcast list should grow after the smoke run."
Assert-True -Condition ((@($broadcasts.items | ForEach-Object { $_.lead_id }) -contains $primaryLeadId)) -Message "Broadcast list should include the lead broadcast created by the smoke flow."
Assert-True -Condition ((@($broadcasts.items | Where-Object { $_.task_id -eq $broadcastResponse.task_id -and $_.status -eq "sent" }).Count) -eq 1) -Message "Scheduled broadcast should be marked sent after the scheduler runs."

$eventTypes = @($events.items | ForEach-Object { $_.event_type })
foreach ($requiredEvent in @("faq_replied", "lead_created", "manual_review_queued", "blacklist_hit", "ignored_group_welcome_disabled", "broadcast_created", "broadcast_sent", "scheduler_run")) {
  Assert-True -Condition ($eventTypes -contains $requiredEvent) -Message "Event stream is missing required event type '$requiredEvent'."
}

Assert-True -Condition ($overview.pending_blacklist_hits -ge 1) -Message "Bot ops overview should reflect the blacklist hit."
Assert-Equal -Actual $overview.pending_welcome_tasks -Expected 0 -Message "Mock workflow should not accumulate pending customer welcome tasks."
Assert-True -Condition ($overview.sent_broadcasts -ge 1) -Message "Bot ops overview should count the sent broadcast."

Write-Host "Mock smoke workflow passed against $BaseUrl"
Write-Host "Lead IDs:" $primaryLeadId "," $manualReviewResponse.lead.lead_id
Write-Host "Events:" ($eventTypes -join ", ")
