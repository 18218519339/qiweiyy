from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from app.api.dependencies import get_pipeline_service
from app.contracts import InboundMessage, MemberEvent
from app.services.pipeline import MessagePipelineService

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


@router.post("/messages", status_code=202)
def ingest_message(
    payload: InboundMessage,
    pipeline: MessagePipelineService = Depends(get_pipeline_service),
):
    if not pipeline.im_gateway.validate_webhook(payload.model_dump(mode="json")):
        raise HTTPException(status_code=400, detail="invalid webhook payload")
    return pipeline.process_message(payload).model_dump(mode="json")


@router.post("/member-events", status_code=202)
def ingest_member_event(
    payload: MemberEvent,
    pipeline: MessagePipelineService = Depends(get_pipeline_service),
):
    return pipeline.process_member_event(payload)
