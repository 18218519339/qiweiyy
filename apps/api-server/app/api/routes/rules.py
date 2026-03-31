from __future__ import annotations

from fastapi import APIRouter, Request

router = APIRouter(tags=["rules"])


@router.get("/rules")
def list_rules(request: Request):
    return {"items": request.app.state.rule_config}
