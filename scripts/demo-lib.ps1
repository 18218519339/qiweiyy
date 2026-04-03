$ErrorActionPreference = "Stop"

function Get-DemoApiBase {
  param(
    [Parameter(Mandatory = $true)][string]$BaseUrl
  )

  return "$BaseUrl/api/v1"
}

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

function Invoke-DemoGet {
  param(
    [Parameter(Mandatory = $true)][string]$Uri
  )

  return Invoke-RestMethod -Uri $Uri -Method Get
}

function Invoke-DemoPost {
  param(
    [Parameter(Mandatory = $true)][string]$Uri,
    [Parameter(Mandatory = $true)]$Body
  )

  $json = $Body | ConvertTo-Json -Depth 8
  $utf8Body = [System.Text.Encoding]::UTF8.GetBytes($json)
  return Invoke-RestMethod -Uri $Uri -Method Post -ContentType "application/json; charset=utf-8" -Body $utf8Body
}

function Test-DemoApiReady {
  param(
    [Parameter(Mandatory = $true)][string]$ApiBase
  )

  try {
    Invoke-DemoGet -Uri "$ApiBase/health" | Out-Null
  }
  catch {
    throw "API is not ready at $ApiBase. Start the backend first, then retry this demo script."
  }
}

function Assert-DemoMockMode {
  param(
    [Parameter(Mandatory = $true)][string]$ApiBase
  )

  $systemConfig = Invoke-DemoGet -Uri "$ApiBase/system/config"
  Assert-Equal -Actual $systemConfig.im_gateway_mode -Expected "mock" -Message "This demo requires IM_GATEWAY_MODE=mock."
  Assert-Equal -Actual $systemConfig.openclaw_enabled -Expected $false -Message "This demo requires OPENCLAW_ENABLED=false."
}

function New-DemoToken {
  return [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds().ToString()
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
    sender_name = "Demo Operator"
    chat_id = "chat-demo-001"
    chat_type = "customer_group"
    content = $Content
    sent_at = "2026-03-30T10:00:00Z"
    raw_payload = @{
      text = $Content
    }
  }
}

function Get-ManualReviewPrompt {
  return (-join ([char[]](0x53C2, 0x8003, 0x4E00, 0x4E0B)))
}

function Assert-EventTypePresent {
  param(
    [Parameter(Mandatory = $true)][string]$ApiBase,
    [Parameter(Mandatory = $true)][string]$EventType,
    [string]$SourceMessageId
  )

  $events = (Invoke-DemoGet -Uri "$ApiBase/events").items
  $filtered = @($events | Where-Object {
    $_.event_type -eq $EventType -and (
      [string]::IsNullOrEmpty($SourceMessageId) -or $_.source_message_id -eq $SourceMessageId
    )
  })
  Assert-True -Condition ($filtered.Count -ge 1) -Message "Missing expected event '$EventType'."
}

function Write-DemoSummary {
  param(
    [Parameter(Mandatory = $true)][string]$Title,
    [Parameter(Mandatory = $true)][string[]]$Lines
  )

  Write-Host ""
  Write-Host "=== $Title ==="
  foreach ($line in $Lines) {
    Write-Host $line
  }
}
