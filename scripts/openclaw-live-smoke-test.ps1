param(
    [string]$BaseUrl = "http://127.0.0.1:8003",
    [string]$Secret = "unit-test-secret"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

function Get-OpenClawSignature {
    param(
        [Parameter(Mandatory = $true)][string]$Secret,
        [Parameter(Mandatory = $true)][string]$JsonBody
    )

    $hmac = [System.Security.Cryptography.HMACSHA256]::new([Text.Encoding]::UTF8.GetBytes($Secret))
    try {
        $hash = $hmac.ComputeHash([Text.Encoding]::UTF8.GetBytes($JsonBody))
        return ([System.BitConverter]::ToString($hash)).Replace("-", "").ToLower()
    }
    finally {
        $hmac.Dispose()
    }
}

function Invoke-OpenClawEvent {
    param(
        [Parameter(Mandatory = $true)][hashtable]$Payload,
        [switch]$BadSignature
    )

    $json = $Payload | ConvertTo-Json -Depth 10 -Compress
    $signature = if ($BadSignature) { "bad-signature" } else { Get-OpenClawSignature -Secret $Secret -JsonBody $json }

    try {
        return Invoke-RestMethod `
            -Uri "$BaseUrl/api/v1/integrations/openclaw/events" `
            -Method Post `
            -ContentType "application/json; charset=utf-8" `
            -Headers @{ "X-OpenClaw-Signature" = $signature } `
            -Body $json
    }
    catch {
        if ($_.Exception.Response -and $_.Exception.Response.GetResponseStream) {
            $reader = [System.IO.StreamReader]::new($_.Exception.Response.GetResponseStream())
            try {
                $body = $reader.ReadToEnd()
            }
            finally {
                $reader.Dispose()
            }
            throw "HTTP error body: $body"
        }
        throw
    }
}

function Assert-True {
    param(
        [Parameter(Mandatory = $true)][bool]$Condition,
        [Parameter(Mandatory = $true)][string]$Message
    )
    if (-not $Condition) {
        throw "ASSERT FAILED: $Message"
    }
}

Write-Host "== OpenClaw live smoke test ==" -ForegroundColor Cyan
Write-Host "BaseUrl: $BaseUrl"

$RunId = "{0:yyyyMMddHHmmssfff}" -f (Get-Date)
Write-Host "RunId: $RunId"

$config = Invoke-RestMethod "$BaseUrl/api/v1/system/config"
Write-Host "`n[1/5] System config"
$config | ConvertTo-Json -Depth 10
Assert-True ($config.im_gateway_mode -eq "openclaw_live") "IM gateway mode must be openclaw_live"
Assert-True ([bool]$config.openclaw_enabled) "OpenClaw must be enabled"

$faqText = -join ([char[]](0x5982,0x4F55,0x62A5,0x4EF7))
$faqEventId = "evt-msg-faq-$RunId"
$faqConversationId = "conv-faq-$RunId"
$faqSenderId = "sender-faq-$RunId"
$faqMessageId = "oc-msg-faq-$RunId"
$leadEventId = "evt-msg-lead-$RunId"
$leadConversationId = "conv-lead-$RunId"
$leadSenderId = "sender-lead-$RunId"
$leadMessageId = "oc-msg-lead-$RunId"
$memberEventId = "evt-member-$RunId"
$memberId = "member-$RunId"

Write-Host "`n[2/5] FAQ event"
$faqPayload = @{
    event_id = $faqEventId
    event_type = "message.received"
    occurred_at = "2026-03-31T10:00:00+00:00"
    conversation = @{
        id = $faqConversationId
        type = "customer_group"
    }
    sender = @{
        id = $faqSenderId
        name = "OpenClaw FAQ User"
    }
    message = @{
        id = $faqMessageId
        text = $faqText
    }
    raw_payload = @{
        channel = "openclaw"
    }
}
$faqResult = Invoke-OpenClawEvent -Payload $faqPayload
$faqResult | ConvertTo-Json -Depth 10
Assert-True ($null -eq $faqResult.lead) "FAQ event should not create a lead"
Assert-True (-not [bool]$faqResult.bot_action.create_lead) "FAQ event should not request lead creation"

Write-Host "`n[3/5] Lead creation event"
$leadPayload = @{
    event_id = $leadEventId
    event_type = "message.received"
    occurred_at = "2026-03-31T10:05:00+00:00"
    conversation = @{
        id = $leadConversationId
        type = "customer_group"
    }
    sender = @{
        id = $leadSenderId
        name = "OpenClaw Buyer"
    }
    message = @{
        id = $leadMessageId
        text = "Need quote for server CPU 8380 qty 200 urgent"
    }
    raw_payload = @{
        channel = "openclaw"
    }
}
$leadResult = Invoke-OpenClawEvent -Payload $leadPayload
$leadResult | ConvertTo-Json -Depth 10
Assert-True ($null -ne $leadResult.lead) "Lead event should create a lead"
Assert-True ($leadResult.lead.category_code -eq "CPU") "Lead category should be CPU"
Assert-True ([bool]$leadResult.bot_action.create_lead) "Lead event should request lead creation"

Write-Host "`n[4/5] Member joined event"
$memberPayload = @{
    event_id = $memberEventId
    event_type = "member.joined"
    occurred_at = "2026-03-31T10:00:00+00:00"
    conversation = @{
        id = "group-cpu-east"
        type = "customer_group"
    }
    member = @{
        id = $memberId
        name = "OpenClaw Supplier"
    }
    raw_payload = @{
        channel = "openclaw"
    }
}
$memberResult = Invoke-OpenClawEvent -Payload $memberPayload
$memberResult | ConvertTo-Json -Depth 10
Assert-True ($memberResult.scheduled_tasks -eq 4) "Member joined event should schedule 4 welcome tasks"

$welcomeTasks = Invoke-RestMethod "$BaseUrl/api/v1/bot-ops/welcome-tasks"
$welcomeTasks | ConvertTo-Json -Depth 10
Assert-True (($welcomeTasks.items | Where-Object { $_.member_id -eq $memberId }).Count -eq 4) "Welcome task list should contain 4 tasks for the current smoke-test member"

Write-Host "`n[5/5] Invalid signature check"
$badSignatureWorked = $false
try {
    Invoke-OpenClawEvent -Payload $faqPayload -BadSignature | Out-Null
    $badSignatureWorked = $true
}
catch {
    Write-Host $_.Exception.Message -ForegroundColor Yellow
}
Assert-True (-not $badSignatureWorked) "Invalid signature request must be rejected"

Write-Host "`nAll OpenClaw live smoke checks passed." -ForegroundColor Green
