from __future__ import annotations

from fastapi import HTTPException, Request

from app.services.pipeline import MessagePipelineService


def get_pipeline_service(request: Request) -> MessagePipelineService:
    return request.app.state.pipeline_service


def get_admin_session_manager(request: Request):
    return request.app.state.admin_session_manager


def require_admin(request: Request) -> str:
    identity = request.app.state.admin_session_manager.read_identity(request)
    if identity is None:
        raise HTTPException(status_code=401, detail="authentication required")
    return identity.username
