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
    api_client = request.app.state.wecom_api_client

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

    if not adapter.is_supported_member_join_event(payload):
        audit_storage.append("wecom_event_ignored", {"dedupe_key": dedupe_key, **event_description})
        return {"status": "ignored", "dedupe_key": dedupe_key, **event_description}

    if api_client is None:
        raise HTTPException(status_code=503, detail="wecom api client is not configured")

    try:
        group_chat = api_client.get_group_chat(payload.get("ChatId") or "")
    except ValueError as exc:
        audit_storage.append(
            "wecom_event_failed",
            {
                "dedupe_key": dedupe_key,
                "reason": "groupchat_get_failed",
                "error": str(exc),
                **event_description,
            },
        )
        pipeline.store.events.append(
            _build_debug_event(
                event_type="wecom_event_failed",
                source_message_id=dedupe_key,
                detail={
                    "reason": "groupchat_get_failed",
                    "error": str(exc),
                    **event_description,
                },
            )
        )
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    candidate_members = _extract_current_members(group_chat)
    previous_members = store.wecom_group_members.get(payload.get("ChatId") or "", [])
    new_members = _resolve_new_members(payload, candidate_members, previous_members)
    store.wecom_group_members[payload.get("ChatId") or ""] = candidate_members

    if not new_members:
        audit_storage.append("wecom_event_ignored", {"dedupe_key": dedupe_key, "reason": "no_new_members", **event_description})
        pipeline.store.events.append(
            _build_debug_event(
                event_type="wecom_event_ignored",
                source_message_id=dedupe_key,
                detail={"reason": "no_new_members", **event_description},
            )
        )
        return {"status": "ignored", "dedupe_key": dedupe_key, "reason": "no_new_members", **event_description}

    member_payload = {**payload, **new_members[0]}
    member_event = adapter.map_member_event(member_payload)
    store.processed_wecom_event_keys.add(dedupe_key)
    audit_storage.append("wecom_event_ingested", {"dedupe_key": dedupe_key, **event_description, "member_count": len(new_members)})
    result = pipeline.process_member_event(member_event)
    audit_storage.append(
        "wecom_event_processed",
        {"dedupe_key": dedupe_key, "group_id": member_event.group_id, "member_id": member_event.member_id},
    )
    return {"status": "processed", "dedupe_key": dedupe_key, **result}


def _build_debug_event(*, event_type: str, source_message_id: str, detail: dict[str, str]):
    from datetime import datetime, timezone

    from app.contracts import EventLog

    return EventLog(
        event_type=event_type,
        source_message_id=source_message_id,
        detail=detail,
        created_at=datetime.now(timezone.utc),
    )


def _extract_current_members(group_chat: dict) -> list[dict[str, str]]:
    members: list[dict[str, str]] = []
    for item in group_chat.get("member_list") or []:
        join_time = str(item.get("join_time") or "0")
        member_id = str(item.get("userid") or item.get("unionid") or item.get("name") or "unknown_member")
        member_name = str(item.get("group_nickname") or item.get("name") or member_id)
        members.append({"member_id": member_id, "member_name": member_name, "JoinTime": join_time})
    members.sort(key=lambda value: int(value.get("JoinTime") or "0"))
    return members


def _resolve_new_members(payload: dict[str, str], current_members: list[dict[str, str]], previous_members: list[dict[str, str]]) -> list[dict[str, str]]:
    previous_ids = {item["member_id"] for item in previous_members}
    if previous_ids:
        return [item for item in current_members if item["member_id"] not in previous_ids]

    member_change_count = int(payload.get("MemChangeCnt") or "0")
    if member_change_count > 0:
        return current_members[-member_change_count:]
    return []
