from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from app.contracts import LeadReviewUpdate, LeadStatusUpdate

router = APIRouter(tags=["leads"])


@router.get("/leads")
def list_leads(request: Request):
    pipeline = request.app.state.pipeline_service
    return {"items": [lead.model_dump(mode="json") for lead in pipeline.list_leads()]}


@router.get("/leads/{lead_id}/matches")
def get_lead_matches(lead_id: str, request: Request):
    pipeline = request.app.state.pipeline_service
    try:
        matches = pipeline.get_lead_matches(lead_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f"Lead not found: {lead_id}") from exc
    return {"items": [match.model_dump(mode="json") for match in matches]}


@router.patch("/leads/{lead_id}/review")
def review_lead(lead_id: str, payload: LeadReviewUpdate, request: Request):
    pipeline = request.app.state.pipeline_service
    try:
        lead = pipeline.review_lead(lead_id, payload)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f"Lead not found: {lead_id}") from exc
    return lead.model_dump(mode="json")


@router.patch("/leads/{lead_id}/status")
def update_lead_status(lead_id: str, payload: LeadStatusUpdate, request: Request):
    pipeline = request.app.state.pipeline_service
    try:
        lead = pipeline.update_lead_status(lead_id, payload)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f"Lead not found: {lead_id}") from exc
    return lead.model_dump(mode="json")
