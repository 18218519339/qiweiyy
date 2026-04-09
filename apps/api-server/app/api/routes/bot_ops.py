from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request, Response

from app.contracts import BroadcastCreateRequest, GroupDirectoryUpsertRequest, SchedulerRunRequest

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


@router.get("/group-directory")
def list_group_directory(request: Request):
    pipeline = request.app.state.pipeline_service
    return {"items": [item.model_dump(mode="json") for item in pipeline.list_group_directory()]}


@router.post("/group-directory", status_code=201)
def create_group_directory_entry(payload: GroupDirectoryUpsertRequest, request: Request):
    pipeline = request.app.state.pipeline_service
    entry = pipeline.create_group_directory_entry(payload)
    return entry.model_dump(mode="json")


@router.put("/group-directory/{entry_id}")
def update_group_directory_entry(entry_id: str, payload: GroupDirectoryUpsertRequest, request: Request):
    pipeline = request.app.state.pipeline_service
    try:
        entry = pipeline.update_group_directory_entry(entry_id, payload)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return entry.model_dump(mode="json")


@router.delete("/group-directory/{entry_id}", status_code=204)
def delete_group_directory_entry(entry_id: str, request: Request):
    pipeline = request.app.state.pipeline_service
    try:
        pipeline.delete_group_directory_entry(entry_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return Response(status_code=204)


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
