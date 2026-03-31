from __future__ import annotations

from fastapi import APIRouter, Request

router = APIRouter(tags=["events"])


@router.get("/events")
def list_events(request: Request):
    pipeline = request.app.state.pipeline_service
    return {"items": [event.model_dump(mode="json") for event in pipeline.list_events()]}
