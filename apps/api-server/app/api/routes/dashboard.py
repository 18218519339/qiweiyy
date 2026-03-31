from __future__ import annotations

from fastapi import APIRouter, Request

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/summary")
def get_dashboard_summary(request: Request):
    return request.app.state.pipeline_service.get_dashboard_summary().model_dump(mode="json")
