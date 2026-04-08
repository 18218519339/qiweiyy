from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.adapters.mock import MockClassifier, NullAuditStorage, WebhookIMGateway
from app.adapters.openclaw import OpenClawIngressAdapter, OpenClawLiveGateway
from app.adapters.wecom import WecomApiClient, WecomCallbackAdapter, WecomDirectGateway
from app.api.routes import (
    bot_ops,
    console,
    dashboard,
    events,
    health,
    integrations_openclaw,
    integrations_wecom,
    leads,
    rules,
    suppliers,
    system,
    webhooks,
)
from app.core.logging import configure_logging
from app.core.settings import Settings, get_settings
from app.contracts import FAQEntry, GroupProfile, SupplierProfile
from app.repositories.memory import MemoryStore
from app.services.pipeline import MessagePipelineService


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging()

    app = FastAPI(title=settings.app_name)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    store = MemoryStore(
        suppliers=_build_mock_suppliers(),
        groups=_build_mock_groups(),
        faq_entries=_build_mock_faq_entries(),
    )
    audit_storage = NullAuditStorage()
    pipeline_service = MessagePipelineService(
        store=store,
        classifier=MockClassifier(),
        im_gateway=_build_im_gateway(settings, audit_storage),
        audit_storage=audit_storage,
    )

    app.state.settings = settings
    app.state.store = store
    app.state.audit_storage = audit_storage
    app.state.pipeline_service = pipeline_service
    app.state.openclaw_ingress_adapter = OpenClawIngressAdapter(settings.openclaw_shared_secret)
    app.state.wecom_callback_adapter = (
        WecomCallbackAdapter(settings.wecom_token, settings.wecom_aes_key, settings.wecom_corp_id)
        if settings.wecom_token and settings.wecom_aes_key
        else None
    )
    app.state.wecom_api_client = (
        WecomApiClient(settings.wecom_corp_id, settings.wecom_secret)
        if settings.wecom_corp_id and settings.wecom_secret
        else None
    )
    app.state.rule_config = [
        {
            "rule_key": "faq_pricing",
            "rule_group": "bot",
            "rule_value": {
                "match": "如何报价",
                "reply": "确认型号、数量、交期后，系统会通知对应专员跟进。",
            },
        },
        {
            "rule_key": "welcome_golden_hour",
            "rule_group": "bot",
            "rule_value": {"stages": ["0m", "5m", "30m", "60m"]},
        },
        {
            "rule_key": "blacklist_external_contact",
            "rule_group": "moderation",
            "rule_value": {"patterns": ["wx:", "wechat", "v:"]},
        },
        {
            "rule_key": "lead_number_format",
            "rule_group": "numbering",
            "rule_value": {"pattern": "{CATEGORY}-{YYMMDD}-{SEQ}-{PRIORITY}"},
        },
    ]

    api_prefix = settings.api_prefix
    app.include_router(webhooks.router, prefix=api_prefix)
    app.include_router(integrations_openclaw.router, prefix=api_prefix)
    app.include_router(integrations_wecom.router, prefix=api_prefix)
    app.include_router(leads.router, prefix=api_prefix)
    app.include_router(events.router, prefix=api_prefix)
    app.include_router(suppliers.router, prefix=api_prefix)
    app.include_router(dashboard.router, prefix=api_prefix)
    app.include_router(bot_ops.router, prefix=api_prefix)
    app.include_router(rules.router, prefix=api_prefix)
    app.include_router(system.router, prefix=api_prefix)
    app.include_router(health.router, prefix=api_prefix)
    app.include_router(console.router)
    return app


def _build_im_gateway(settings: Settings, audit_storage: NullAuditStorage):
    if settings.im_gateway_mode == "openclaw_live":
        return OpenClawLiveGateway(
            base_url=settings.openclaw_base_url,
            shared_secret=settings.openclaw_shared_secret,
            outbound_enabled=settings.openclaw_outbound_enabled,
            request_timeout_seconds=settings.openclaw_request_timeout_seconds,
            audit_storage=audit_storage,
        )
    if settings.im_gateway_mode == "wecom_direct":
        return WecomDirectGateway()
    return WebhookIMGateway()


def _build_mock_suppliers() -> list[SupplierProfile]:
    return [
        SupplierProfile(
            supplier_id="sup-001",
            supplier_code="CPU-HD-015-S",
            supplier_name="华东 CPU 现货商",
            category_codes=["CPU"],
            regions=["华东", "华南"],
            credit_level="S",
            supply_modes=["spot", "agent"],
            response_eta_hours=2,
            inventory_status="spot",
            tags=["Intel", "8380", "spot"],
        ),
        SupplierProfile(
            supplier_id="sup-002",
            supplier_code="CPU-HB-008-A",
            supplier_name="华北 CPU 渠道商",
            category_codes=["CPU"],
            regions=["华北", "华东"],
            credit_level="A",
            supply_modes=["futures", "distribution"],
            response_eta_hours=6,
            inventory_status="futures",
            tags=["Intel", "8452"],
        ),
        SupplierProfile(
            supplier_id="sup-003",
            supplier_code="GPU-HB-022-A",
            supplier_name="算力 GPU 合作商",
            category_codes=["GPU"],
            regions=["华北", "华东"],
            credit_level="A",
            supply_modes=["spot", "project"],
            response_eta_hours=4,
            inventory_status="spot",
            tags=["A100", "H100"],
        ),
        SupplierProfile(
            supplier_id="sup-004",
            supplier_code="MEM-HN-011-S",
            supplier_name="服务器内存工厂",
            category_codes=["MEM", "CHP"],
            regions=["华南", "华东"],
            credit_level="S",
            supply_modes=["spot", "agent"],
            response_eta_hours=3,
            inventory_status="spot",
            tags=["DDR4", "DDR5", "ECC"],
        ),
        SupplierProfile(
            supplier_id="sup-005",
            supplier_code="SVR-HN-006-B",
            supplier_name="服务器集成服务商",
            category_codes=["SVR", "ACC"],
            regions=["华南", "西南"],
            credit_level="B",
            supply_modes=["project", "custom"],
            response_eta_hours=12,
            inventory_status="project",
            tags=["server", "accessory", "integration"],
        ),
    ]


def _build_mock_groups() -> list[GroupProfile]:
    return [
        GroupProfile(
            group_id="group-cpu-east",
            group_name="B端 CPU 需求群（华东）",
            category_codes=["CPU"],
            allow_broadcast=True,
            qa_only=False,
            admins=["ops_cpu_001"],
        ),
        GroupProfile(
            group_id="group-gpu-north",
            group_name="B端 GPU 需求群（华北）",
            category_codes=["GPU"],
            allow_broadcast=True,
            qa_only=False,
            admins=["ops_gpu_001"],
        ),
        GroupProfile(
            group_id="group-faq-lobby",
            group_name="供应商 FAQ 服务大厅",
            category_codes=["UNKNOWN", "FAQ"],
            allow_broadcast=False,
            qa_only=True,
            admins=["ops_service_001"],
        ),
    ]


def _build_mock_faq_entries() -> list[FAQEntry]:
    return [
        FAQEntry(
            faq_code="faq_pricing",
            question="如何报价",
            answer="报价流程：确认型号、数量、交期后回复标准格式，系统会通知对应专员跟进。",
        ),
        FAQEntry(
            faq_code="faq_join_group",
            question="如何入群",
            answer="入群后请在 1 小时内完成自我介绍，格式：category/spec/region/contact/in_stock。",
        ),
        FAQEntry(
            faq_code="faq_publish_demand",
            question="如何发布需求",
            answer="发布需求请按模板填写：品类、规格、数量、交期、地区、联系方式。",
        ),
    ]


app = create_app()
