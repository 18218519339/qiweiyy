from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel


router = APIRouter(prefix="/auth", tags=["auth"])


class LoginRequest(BaseModel):
    username: str
    password: str


class AdminIdentityResponse(BaseModel):
    username: str


@router.post("/login", response_model=AdminIdentityResponse)
def login(payload: LoginRequest, request: Request):
    auth = request.app.state.admin_session_manager
    if not auth.authenticate(payload.username, payload.password):
        raise HTTPException(status_code=401, detail="invalid credentials")

    response = JSONResponse({"username": auth.username})
    auth.set_login_cookie(response, secure=request.url.scheme == "https")
    return response


@router.post("/logout")
def logout(request: Request):
    response = JSONResponse({"ok": True})
    request.app.state.admin_session_manager.clear_login_cookie(response, secure=request.url.scheme == "https")
    return response


@router.get("/me", response_model=AdminIdentityResponse)
def me(request: Request):
    identity = request.app.state.admin_session_manager.read_identity(request)
    if identity is None:
        raise HTTPException(status_code=401, detail="authentication required")
    return {"username": identity.username}
