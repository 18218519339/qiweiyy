from __future__ import annotations

from fastapi import APIRouter, Request

router = APIRouter(tags=["suppliers"])


@router.get("/suppliers")
def list_suppliers(request: Request):
    pipeline = request.app.state.pipeline_service
    return {"items": [supplier.model_dump(mode="json") for supplier in pipeline.list_suppliers()]}
