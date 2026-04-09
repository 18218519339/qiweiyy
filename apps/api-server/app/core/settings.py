from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Literal


@dataclass(slots=True)
class Settings:
    app_name: str = "project-foundation-api"
    api_prefix: str = "/api/v1"
    environment: str = "development"
    database_url: str = "postgresql://postgres:postgres@localhost:5432/project_foundation"
    redis_url: str = "redis://localhost:6379/0"
    im_gateway_mode: Literal["mock", "openclaw_live", "wecom_direct"] = "mock"
    openclaw_enabled: bool = False
    openclaw_shared_secret: str = ""
    openclaw_base_url: str = ""
    openclaw_outbound_enabled: bool = False
    openclaw_request_timeout_seconds: float = 5.0
    wecom_enabled: bool = False
    wecom_corp_id: str = ""
    wecom_agent_id: str = ""
    wecom_secret: str = ""
    wecom_token: str = ""
    wecom_aes_key: str = ""
    wecom_customer_welcome_enabled: bool = False
    wecom_group_mass_enabled: bool = False
    admin_username: str = ""
    admin_password: str = ""
    admin_session_secret: str = ""

    @property
    def use_mock_adapters(self) -> bool:
        return self.im_gateway_mode == "mock"

    @property
    def wecom_callback_configured(self) -> bool:
        return self.wecom_enabled and bool(self.wecom_token and self.wecom_aes_key and self.wecom_corp_id)

    @property
    def wecom_group_mass_configured(self) -> bool:
        return self.wecom_group_mass_enabled and bool(self.wecom_corp_id and self.wecom_secret and self.wecom_agent_id)


def get_settings() -> Settings:
    settings = Settings(
        app_name=os.getenv("APP_NAME", "project-foundation-api"),
        api_prefix=os.getenv("API_PREFIX", "/api/v1"),
        environment=os.getenv("ENVIRONMENT", "development"),
        database_url=os.getenv(
            "DATABASE_URL",
            "postgresql://postgres:postgres@localhost:5432/project_foundation",
        ),
        redis_url=os.getenv("REDIS_URL", "redis://localhost:6379/0"),
        im_gateway_mode=(
            "mock"
            if os.getenv("IM_GATEWAY_MODE") is None
            and os.getenv("USE_MOCK_ADAPTERS", "true").lower() == "true"
            else os.getenv("IM_GATEWAY_MODE", "openclaw_live").lower()
        ),
        openclaw_enabled=os.getenv("OPENCLAW_ENABLED", "false").lower() == "true",
        openclaw_shared_secret=os.getenv("OPENCLAW_SHARED_SECRET", ""),
        openclaw_base_url=os.getenv("OPENCLAW_BASE_URL", "").rstrip("/"),
        openclaw_outbound_enabled=os.getenv("OPENCLAW_OUTBOUND_ENABLED", "false").lower() == "true",
        openclaw_request_timeout_seconds=float(os.getenv("OPENCLAW_REQUEST_TIMEOUT_SECONDS", "5.0")),
        wecom_enabled=os.getenv("WECOM_ENABLED", "false").lower() == "true",
        wecom_corp_id=os.getenv("WECOM_CORP_ID", ""),
        wecom_agent_id=os.getenv("WECOM_AGENT_ID", ""),
        wecom_secret=os.getenv("WECOM_SECRET", ""),
        wecom_token=os.getenv("WECOM_TOKEN", ""),
        wecom_aes_key=os.getenv("WECOM_AES_KEY", ""),
        wecom_customer_welcome_enabled=os.getenv("WECOM_CUSTOMER_WELCOME_ENABLED", "false").lower() == "true",
        wecom_group_mass_enabled=os.getenv("WECOM_GROUP_MASS_ENABLED", "false").lower() == "true",
        admin_username=os.getenv("ADMIN_USERNAME", ""),
        admin_password=os.getenv("ADMIN_PASSWORD", ""),
        admin_session_secret=os.getenv("ADMIN_SESSION_SECRET", ""),
    )
    missing_auth_settings = [
        env_name
        for env_name, value in (
            ("ADMIN_USERNAME", settings.admin_username),
            ("ADMIN_PASSWORD", settings.admin_password),
            ("ADMIN_SESSION_SECRET", settings.admin_session_secret),
        )
        if not value
    ]
    if missing_auth_settings:
        missing = ", ".join(missing_auth_settings)
        raise RuntimeError(f"missing required admin auth settings: {missing}")
    return settings
