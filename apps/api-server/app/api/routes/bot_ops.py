from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from app.contracts import BroadcastCreateRequest, SchedulerRunRequest

router = APIRouter(prefix="/bot-ops", tags=["bot-ops"])


@router.get("/overview")
def get_bot_ops_overview(request: Request):
    pipeline = request.app.state.pipeline_service
    return pipeline.get_bot_ops_overview().model_dump(mode="json")


@router.get("/groups")
def list_groups(request: Request):
    pipeline = request.app.state.pipeline_service
    return {"items": [group.model_dump(mode="json") for group in pipeline.list_groups()]}


@router.get("/blacklist")
def list_blacklist_hits(request: Request):
    pipeline = request.app.state.pipeline_service
    return {"items": [item.model_dump(mode="json") for item in pipeline.list_blacklist_hits()]}


@router.get("/welcome-tasks")
def list_welcome_tasks(request: Request):
    pipeline = request.app.state.pipeline_service
    return {"items": [item.model_dump(mode="json") for item in pipeline.list_welcome_tasks()]}


@router.get("/broadcasts")
def list_broadcasts(request: Request):
    pipeline = request.app.state.pipeline_service
    return {"items": [item.model_dump(mode="json") for item in pipeline.list_broadcasts()]}


@router.post("/broadcasts", status_code=202)
def create_broadcast(payload: BroadcastCreateRequest, request: Request):
    pipeline = request.app.state.pipeline_service
    try:
        task = pipeline.create_broadcast(payload)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return task.model_dump(mode="json")


@router.post("/scheduler/run-due")
def run_due_scheduler(payload: SchedulerRunRequest, request: Request):
    pipeline = request.app.state.pipeline_service
    return pipeline.run_due_scheduler(payload)
