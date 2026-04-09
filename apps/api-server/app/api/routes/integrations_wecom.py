from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse

router = APIRouter(prefix="/integrations/wecom", tags=["integrations"])


@router.get("/callback", response_class=PlainTextResponse)
async def verify_wecom_callback(
    request: Request,
    msg_signature: str = Query(...),
    timestamp: str = Query(...),
    nonce: str = Query(...),
    echostr: str = Query(...),
):
    settings = request.app.state.settings
    if not settings.wecom_enabled:
        raise HTTPException(status_code=503, detail="wecom integration is disabled")

    adapter = request.app.state.wecom_callback_adapter
    if adapter is None:
        raise HTTPException(status_code=503, detail="wecom callback adapter is not configured")
    try:
        return adapter.verify_url(
            msg_signature=msg_signature,
            timestamp=timestamp,
            nonce=nonce,
            echostr=echostr,
        )
    except PermissionError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/callback")
async def handle_wecom_callback(
    request: Request,
    msg_signature: str = Query(...),
    timestamp: str = Query(...),
    nonce: str = Query(...),
):
    settings = request.app.state.settings
    if not settings.wecom_enabled:
        raise HTTPException(status_code=503, detail="wecom integration is disabled")

    adapter = request.app.state.wecom_callback_adapter
    if adapter is None:
        raise HTTPException(status_code=503, detail="wecom callback adapter is not configured")
    store = request.app.state.store
    audit_storage = request.app.state.audit_storage
    pipeline = request.app.state.pipeline_service

    try:
        body = (await request.body()).decode("utf-8")
        payload = adapter.parse_callback(
            msg_signature=msg_signature,
            timestamp=timestamp,
            nonce=nonce,
            body=body,
        )
    except PermissionError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    dedupe_key = adapter.build_dedupe_key(payload)
    event_description = adapter.describe_event(payload)
    if dedupe_key in store.processed_wecom_event_keys:
        audit_storage.append("wecom_event_duplicate", {"dedupe_key": dedupe_key, **event_description})
        return {"status": "duplicate", "dedupe_key": dedupe_key}

    if adapter.is_supported_external_contact_event(payload):
        external_contact_event = adapter.map_external_contact_event(payload)
        store.processed_wecom_event_keys.add(dedupe_key)
        audit_storage.append("wecom_event_ingested", {"dedupe_key": dedupe_key, **event_description})
        landing_page_url = str(request.base_url).rstrip("/") + "/directory/groups"
        result = pipeline.process_external_contact_event(external_contact_event, landing_page_url=landing_page_url)
        audit_storage.append(
            "wecom_event_processed",
            {"dedupe_key": dedupe_key, "external_user_id": external_contact_event.external_user_id},
        )
        return {"status": "processed", "dedupe_key": dedupe_key, **result}

    if adapter.is_supported_member_join_event(payload):
        member_event = adapter.map_member_event(payload)
        store.processed_wecom_event_keys.add(dedupe_key)
        audit_storage.append(
            "wecom_event_ignored",
            {"dedupe_key": dedupe_key, "reason": "group_welcome_disabled", **event_description},
        )
        pipeline.process_member_event(member_event)
        return {"status": "ignored", "dedupe_key": dedupe_key, "reason": "group_welcome_disabled", **event_description}

    audit_storage.append("wecom_event_ignored", {"dedupe_key": dedupe_key, **event_description})
    return {"status": "ignored", "dedupe_key": dedupe_key, **event_description}
