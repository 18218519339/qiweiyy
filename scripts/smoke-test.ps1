try {
  Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/health" -Method Get | Out-Null
}
catch {
  throw "API is not ready. Start the backend first, then retry smoke-test.ps1."
}

$body = @{
  source = "mock-webhook"
  source_message_id = "msg-smoke-001"
  sender_id = "sender-smoke-001"
  sender_name = "Smoke Tester"
  chat_id = "chat-smoke-001"
  chat_type = "customer_group"
  content = "Need quote for server CPU 8380 qty 200"
  sent_at = "2026-03-30T10:00:00Z"
  raw_payload = @{
    text = "Need quote for server CPU 8380 qty 200"
  }
} | ConvertTo-Json -Depth 5

Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/webhooks/messages" -Method Post -ContentType "application/json" -Body $body
