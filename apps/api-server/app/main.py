from __future__ import annotations

from pathlib import Path

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.adapters.mock import MockClassifier, NullAuditStorage, WebhookIMGateway
from app.adapters.openclaw import OpenClawIngressAdapter, OpenClawLiveGateway
from app.adapters.wecom import WecomApiClient, WecomCallbackAdapter, WecomDirectGateway
from app.api.dependencies import require_admin
from app.api.routes import (
    auth,
    bot_ops,
    console,
    dashboard,
    events,
    health,
    integrations_openclaw,
    integrations_wecom,
    leads,
    public,
    rules,
    suppliers,
    system,
    webhooks,
)
from app.core.auth import AdminSessionManager
from app.core.logging import configure_logging
from app.core.settings import Settings, get_settings
from app.contracts import FAQEntry, GroupDirectoryEntry, GroupProfile, SupplierProfile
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
    static_dir = Path(__file__).resolve().parents[1] / "static"
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

    store = MemoryStore(
        suppliers=_build_mock_suppliers(),
        groups=_build_mock_groups(),
        group_directory_entries=_build_group_directory_entries(),
        faq_entries=_build_mock_faq_entries(),
    )
    audit_storage = NullAuditStorage()
    wecom_api_client = (
        WecomApiClient(settings.wecom_corp_id, settings.wecom_secret, settings.wecom_agent_id)
        if settings.wecom_corp_id and settings.wecom_secret
        else None
    )
    pipeline_service = MessagePipelineService(
        store=store,
        classifier=MockClassifier(),
        im_gateway=_build_im_gateway(settings, audit_storage, store, wecom_api_client),
        audit_storage=audit_storage,
    )
    admin_session_manager = AdminSessionManager(
        username=settings.admin_username,
        password=settings.admin_password,
        session_secret=settings.admin_session_secret,
    )

    app.state.settings = settings
    app.state.store = store
    app.state.audit_storage = audit_storage
    app.state.pipeline_service = pipeline_service
    app.state.admin_session_manager = admin_session_manager
    app.state.openclaw_ingress_adapter = OpenClawIngressAdapter(settings.openclaw_shared_secret)
    app.state.wecom_callback_adapter = (
        WecomCallbackAdapter(settings.wecom_token, settings.wecom_aes_key, settings.wecom_corp_id)
        if settings.wecom_token and settings.wecom_aes_key
        else None
    )
    app.state.wecom_api_client = wecom_api_client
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
            "rule_key": "customer_welcome_template",
            "rule_group": "bot",
            "rule_value": {
                "message": "欢迎添加企业微信。我们整理了当前需求群导航页，您可以按品类查看对应群二维码并扫码进群：{landing_page_url}",
            },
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
    app.include_router(auth.router, prefix=api_prefix)
    app.include_router(public.api_router, prefix=api_prefix)
    app.include_router(leads.router, prefix=api_prefix, dependencies=[Depends(require_admin)])
    app.include_router(events.router, prefix=api_prefix, dependencies=[Depends(require_admin)])
    app.include_router(suppliers.router, prefix=api_prefix, dependencies=[Depends(require_admin)])
    app.include_router(dashboard.router, prefix=api_prefix, dependencies=[Depends(require_admin)])
    app.include_router(bot_ops.router, prefix=api_prefix, dependencies=[Depends(require_admin)])
    app.include_router(rules.router, prefix=api_prefix, dependencies=[Depends(require_admin)])
    app.include_router(system.router, prefix=api_prefix, dependencies=[Depends(require_admin)])
    app.include_router(health.router, prefix=api_prefix)
    app.include_router(public.page_router)
    app.include_router(console.router)
    return app


def _build_im_gateway(
    settings: Settings,
    audit_storage: NullAuditStorage,
    store: MemoryStore,
    wecom_api_client: WecomApiClient | None,
):
    if settings.im_gateway_mode == "openclaw_live":
        return OpenClawLiveGateway(
            base_url=settings.openclaw_base_url,
            shared_secret=settings.openclaw_shared_secret,
            outbound_enabled=settings.openclaw_outbound_enabled,
            request_timeout_seconds=settings.openclaw_request_timeout_seconds,
            audit_storage=audit_storage,
        )
    if settings.im_gateway_mode == "wecom_direct":
        return WecomDirectGateway(
            api_client=wecom_api_client,
            store=store,
            customer_welcome_enabled=settings.wecom_customer_welcome_enabled,
            group_mass_enabled=settings.wecom_group_mass_enabled,
        )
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


def _build_group_directory_entries() -> list[GroupDirectoryEntry]:
    return [
        GroupDirectoryEntry(
            entry_id="dir-001",
            group_name="B端-CPU 服务器处理器需求群",
            segment="B",
            category_label="CPU",
            qr_code_url="/static/group-qr/b-cpu.jpg",
            sort_order=10,
            is_enabled=True,
            notes="适合服务器 CPU、国产 CPU 相关需求。",
        ),
        GroupDirectoryEntry(
            entry_id="dir-002",
            group_name="B端-GPU 显卡/计算卡需求群",
            segment="B",
            category_label="GPU",
            qr_code_url="/static/group-qr/b-gpu.jpg",
            sort_order=20,
            is_enabled=True,
            notes="适合算力卡、显卡、AI 训练卡相关需求。",
        ),
        GroupDirectoryEntry(
            entry_id="dir-003",
            group_name="B端-内存 服务器内存需求群",
            segment="B",
            category_label="内存",
            qr_code_url="https://example.com/qr/b-memory.png",
            sort_order=30,
            is_enabled=True,
            notes="适合 ECC、DDR4、DDR5 服务器内存需求。",
        ),
        GroupDirectoryEntry(
            entry_id="dir-004",
            group_name="B端-整机 服务器/国产整机需求群",
            segment="B",
            category_label="整机",
            qr_code_url="https://example.com/qr/b-server.png",
            sort_order=40,
            is_enabled=True,
            notes="适合服务器整机、国产化整机项目。",
        ),
        GroupDirectoryEntry(
            entry_id="dir-005",
            group_name="B端-配件 服务器配件群",
            segment="B",
            category_label="配件",
            qr_code_url="https://example.com/qr/b-accessory.png",
            sort_order=50,
            is_enabled=True,
            notes="适合散热、硬盘、网卡、电源等配件需求。",
        ),
        GroupDirectoryEntry(
            entry_id="dir-006",
            group_name="B端-颗粒 内存颗粒群",
            segment="B",
            category_label="颗粒",
            qr_code_url="https://example.com/qr/b-chip.png",
            sort_order=60,
            is_enabled=True,
            notes="适合内存颗粒、上游芯片需求。",
        ),
        GroupDirectoryEntry(
            entry_id="dir-007",
            group_name="C端 内存显卡需求群",
            segment="C",
            category_label="C端",
            qr_code_url="https://example.com/qr/c-retail.png",
            sort_order=70,
            is_enabled=True,
            notes="适合个人用户的内存和显卡需求。",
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
