from __future__ import annotations

from fastapi import Request

from app.services.pipeline import MessagePipelineService


def get_pipeline_service(request: Request) -> MessagePipelineService:
    return request.app.state.pipeline_service
