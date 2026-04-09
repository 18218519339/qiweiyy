from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

router = APIRouter(prefix="/integrations/openclaw", tags=["integrations"])


@router.post("/events", status_code=202)
async def ingest_openclaw_event(request: Request):
    settings = request.app.state.settings
    if not settings.openclaw_enabled:
        raise HTTPException(status_code=503, detail="openclaw integration is disabled")

    payload = await request.json()
    signature = request.headers.get("X-OpenClaw-Signature")
    adapter = request.app.state.openclaw_ingress_adapter
    if not adapter.verify_signature(payload, signature):
        raise HTTPException(status_code=401, detail="invalid openclaw signature")

    pipeline = request.app.state.pipeline_service
    audit_storage = request.app.state.audit_storage
    event_type = payload.get("event_type")
    event_id = str(payload.get("event_id") or "unknown_event")

    if event_type == "message.received":
        internal_message = adapter.map_message_event(payload)
        audit_storage.append(
            "openclaw_event_ingested",
            {
                "event_id": event_id,
                "event_type": event_type,
                "chat_id": internal_message.chat_id,
                "mapped_to": "InboundMessage",
            },
        )
        result = pipeline.process_message(internal_message).model_dump(mode="json")
        audit_storage.append(
            "openclaw_event_processed",
            {
                "event_id": event_id,
                "event_type": event_type,
                "result_type": "message_processed",
                "lead_id": result.get("lead", {}).get("lead_id") if result.get("lead") else None,
            },
        )
        return result

    if event_type == "member.joined":
        internal_event = adapter.map_member_event(payload)
        audit_storage.append(
            "openclaw_event_ingested",
            {
                "event_id": event_id,
                "event_type": event_type,
                "group_id": internal_event.group_id,
                "mapped_to": "MemberEvent",
            },
        )
        result = pipeline.process_member_event(internal_event, allow_group_welcome=True)
        audit_storage.append(
            "openclaw_event_processed",
            {
                "event_id": event_id,
                "event_type": event_type,
                "result_type": "member_event_processed",
                "member_id": result.get("member_id"),
            },
        )
        return result

    raise HTTPException(status_code=400, detail=f"unsupported openclaw event type: {event_type}")
