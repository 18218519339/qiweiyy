from __future__ import annotations

from fastapi import APIRouter, Request

router = APIRouter(prefix="/system", tags=["system"])


@router.get("/config")
def get_system_config(request: Request):
    settings = request.app.state.settings
    return {
        "environment": settings.environment,
        "api_prefix": settings.api_prefix,
        "use_mock_adapters": settings.use_mock_adapters,
        "im_gateway_mode": settings.im_gateway_mode,
        "active_integration": settings.im_gateway_mode,
        "openclaw_enabled": settings.openclaw_enabled,
        "openclaw_base_url": settings.openclaw_base_url,
        "openclaw_outbound_enabled": settings.openclaw_outbound_enabled,
        "wecom_enabled": settings.wecom_enabled,
        "wecom_callback_configured": settings.wecom_callback_configured,
        "wecom_customer_welcome_enabled": settings.wecom_customer_welcome_enabled,
        "wecom_group_mass_enabled": settings.wecom_group_mass_enabled,
        "wecom_group_mass_configured": settings.wecom_group_mass_configured,
        "wecom_corp_id": settings.wecom_corp_id,
        "wecom_agent_id": settings.wecom_agent_id,
    }
