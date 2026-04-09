import { useEffect, useState } from "react";
import { Button, Card, Col, Layout, List, Row, Space, Statistic, Tabs, Tag, Typography, message } from "antd";
import BotOpsWorkbench from "../components/BotOpsWorkbench";
import LeadBoard from "../components/LeadBoard";
import MatchWorkbench from "../components/MatchWorkbench";
import ReviewWorkbench from "../components/ReviewWorkbench";
import {
  UnauthorizedError,
  createBroadcastTask,
  createGroupDirectoryEntry,
  deleteGroupDirectoryEntry,
  fetchBlacklistHits,
  fetchBotOpsOverview,
  fetchBroadcastTasks,
  fetchDashboardSummary,
  fetchEvents,
  fetchGroupDirectory,
  fetchGroups,
  fetchHealth,
  fetchLeadMatches,
  fetchLeads,
  fetchSuppliers,
  fetchSystemConfig,
  fetchWelcomeTasks,
  getPublicDirectoryPreviewUrl,
  reviewLead,
  runDueScheduler,
  updateGroupDirectoryEntry,
  updateLeadStatus,
} from "../lib/api";
import { formatEventLabel, formatHealth, formatLeadStatus, formatTaskStatus } from "../lib/display";
import type {
  AdminUser,
  BlacklistHitItem,
  BotOpsOverview,
  BroadcastTaskItem,
  DashboardSummary,
  EventItem,
  GroupDirectoryEntryItem,
  GroupItem,
  LeadItem,
  MatchItem,
  SupplierItem,
  SystemConfigItem,
  WelcomeTaskItem,
} from "../types";

const { Header, Content } = Layout;

const initialSummary: DashboardSummary = {
  total_leads: 0,
  pending_assignment: 0,
  manual_review: 0,
  quoting: 0,
  closed_won: 0,
  high_priority: 0,
  supplier_count: 0,
  top_categories: [],
};

const initialBotOps: BotOpsOverview = {
  faq_count: 0,
  active_groups: 0,
  pending_blacklist_hits: 0,
  pending_welcome_tasks: 0,
  sent_broadcasts: 0,
};

const initialSystemConfig: SystemConfigItem = {
  environment: "development",
  api_prefix: "/api/v1",
  use_mock_adapters: true,
  im_gateway_mode: "mock",
  active_integration: "mock",
  openclaw_enabled: false,
  openclaw_base_url: "",
  openclaw_outbound_enabled: false,
  wecom_enabled: false,
  wecom_callback_configured: false,
  wecom_customer_welcome_enabled: false,
  wecom_group_mass_enabled: false,
  wecom_group_mass_configured: false,
  wecom_corp_id: "",
  wecom_agent_id: "",
};

const scrollPanelStyle = {
  maxHeight: "min(42vh, 360px)",
  overflowY: "auto" as const,
  paddingRight: 8,
};

type Props = {
  currentUser: AdminUser;
  onLogout: () => Promise<void>;
};

function statusTagColor(status: string): string {
  if (status === "failed") return "red";
  if (status === "pending") return "blue";
  if (status === "sent") return "green";
  if (status === "ignored") return "default";
  return "default";
}

export default function Dashboard({ currentUser, onLogout }: Props) {
  const [health, setHealth] = useState("loading");
  const [leads, setLeads] = useState<LeadItem[]>([]);
  const [events, setEvents] = useState<EventItem[]>([]);
  const [suppliers, setSuppliers] = useState<SupplierItem[]>([]);
  const [summary, setSummary] = useState<DashboardSummary>(initialSummary);
  const [selectedLead, setSelectedLead] = useState<LeadItem | null>(null);
  const [matches, setMatches] = useState<MatchItem[]>([]);
  const [groups, setGroups] = useState<GroupItem[]>([]);
  const [groupDirectory, setGroupDirectory] = useState<GroupDirectoryEntryItem[]>([]);
  const [blacklistHits, setBlacklistHits] = useState<BlacklistHitItem[]>([]);
  const [welcomeTasks, setWelcomeTasks] = useState<WelcomeTaskItem[]>([]);
  const [broadcasts, setBroadcasts] = useState<BroadcastTaskItem[]>([]);
  const [botOpsOverview, setBotOpsOverview] = useState<BotOpsOverview>(initialBotOps);
  const [systemConfig, setSystemConfig] = useState<SystemConfigItem>(initialSystemConfig);
  const [publicDirectoryPreviewUrl, setPublicDirectoryPreviewUrl] = useState<string | null>(null);
  const [messageApi, contextHolder] = message.useMessage();

  const recentEvents = [...events].sort((left, right) => right.created_at.localeCompare(left.created_at)).slice(0, 8);

  async function loadDashboard() {
    const [
      healthData,
      leadsData,
      eventsData,
      suppliersData,
      summaryData,
      groupsData,
      groupDirectoryData,
      blacklistData,
      welcomeData,
      broadcastData,
      botOpsData,
      systemConfigData,
      previewUrl,
    ] = await Promise.all([
      fetchHealth(),
      fetchLeads(),
      fetchEvents(),
      fetchSuppliers(),
      fetchDashboardSummary(),
      fetchGroups(),
      fetchGroupDirectory(),
      fetchBlacklistHits(),
      fetchWelcomeTasks(),
      fetchBroadcastTasks(),
      fetchBotOpsOverview(),
      fetchSystemConfig(),
      getPublicDirectoryPreviewUrl(),
    ]);

    setHealth(healthData.status);
    setLeads(leadsData.items);
    setEvents(eventsData.items);
    setSuppliers(suppliersData.items);
    setSummary(summaryData);
    setGroups(groupsData.items);
    setGroupDirectory(groupDirectoryData.items);
    setBlacklistHits(blacklistData.items);
    setWelcomeTasks(welcomeData.items);
    setBroadcasts(broadcastData.items);
    setBotOpsOverview(botOpsData);
    setSystemConfig(systemConfigData);
    setPublicDirectoryPreviewUrl(previewUrl);

    if (selectedLead) {
      const refreshedLead = leadsData.items.find((item) => item.lead_id === selectedLead.lead_id) ?? null;
      setSelectedLead(refreshedLead);
    }
  }

  useEffect(() => {
    void loadDashboard().catch((error) => {
      if (!(error instanceof UnauthorizedError)) {
        void messageApi.error("加载后台数据失败，请稍后重试。");
      }
    });
  }, [messageApi]);

  async function openMatches(lead: LeadItem) {
    setSelectedLead(lead);
    const response = await fetchLeadMatches(lead.lead_id);
    setMatches(response.items);
  }

  async function handleQuickAdvance(lead: LeadItem) {
    const nextStatus =
      lead.status === "pending_assignment"
        ? "assigned"
        : lead.status === "assigned"
          ? "quoting"
          : "negotiating";

    await updateLeadStatus(lead.lead_id, {
      status: nextStatus,
      assigned_to: lead.assigned_to ?? "sales_triage_001",
    });

    await loadDashboard();
    if (selectedLead?.lead_id === lead.lead_id) {
      await openMatches({ ...lead, status: nextStatus });
    }

    void messageApi.success(`线索 ${lead.lead_id} 已推进到 ${formatLeadStatus(nextStatus)}。`);
  }

  async function handleReviewSubmit(
    lead: LeadItem,
    values: { assigned_to: string; category_code: string; priority: "A" | "B" | "C"; review_reason: string },
  ) {
    await reviewLead(lead.lead_id, {
      ...values,
      status: "assigned",
      tags: [`category:${values.category_code}`, `priority:${values.priority}`],
    });
    await loadDashboard();
    void messageApi.success(`线索 ${lead.lead_id} 已完成复核。`);
  }

  async function handleCreateBroadcast(payload: { lead_id: string; group_id: string }) {
    await createBroadcastTask(payload);
    await loadDashboard();
    void messageApi.success("播报任务已创建。");
  }

  async function handleRunScheduler() {
    const result = await runDueScheduler(new Date().toISOString());
    await loadDashboard();
    void messageApi.success(`已执行 ${result.triggered_count} 个到期任务。`);
  }

  async function handleCreateGroupDirectory(payload: Omit<GroupDirectoryEntryItem, "entry_id">) {
    await createGroupDirectoryEntry(payload);
    await loadDashboard();
    void messageApi.success("群入口已创建。");
  }

  async function handleUpdateGroupDirectory(entryId: string, payload: Omit<GroupDirectoryEntryItem, "entry_id">) {
    await updateGroupDirectoryEntry(entryId, payload);
    await loadDashboard();
    void messageApi.success("群入口已更新。");
  }

  async function handleDeleteGroupDirectory(entryId: string) {
    await deleteGroupDirectoryEntry(entryId);
    await loadDashboard();
    void messageApi.success("群入口已删除。");
  }

  return (
    <Layout style={{ minHeight: "100vh", background: "#f5f7fa" }}>
      {contextHolder}
      <Header style={{ background: "#101828", display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <Typography.Title level={3} style={{ color: "#fff", margin: 0 }}>
          线索与机器人运营控制台
        </Typography.Title>
        <Space wrap>
          <Tag color="blue">{currentUser.username}</Tag>
          <Tag color={health === "ok" ? "green" : "orange"}>{formatHealth(health)}</Tag>
          <Button onClick={() => void onLogout()}>退出登录</Button>
        </Space>
      </Header>
      <Content style={{ padding: 24 }}>
        <Space direction="vertical" size="large" style={{ width: "100%" }}>
          <Row gutter={16}>
            <Col span={4}>
              <Card>
                <Statistic title="线索总数" value={summary.total_leads} />
              </Card>
            </Col>
            <Col span={4}>
              <Card>
                <Statistic title="待分配" value={summary.pending_assignment} />
              </Card>
            </Col>
            <Col span={4}>
              <Card>
                <Statistic title="待复核" value={summary.manual_review} />
              </Card>
            </Col>
            <Col span={4}>
              <Card>
                <Statistic title="报价中" value={summary.quoting} />
              </Card>
            </Col>
            <Col span={4}>
              <Card>
                <Statistic title="已成交" value={summary.closed_won} />
              </Card>
            </Col>
            <Col span={4}>
              <Card>
                <Statistic title="供应商数" value={summary.supplier_count} />
              </Card>
            </Col>
          </Row>

          <Card>
            <Space direction="vertical" size="middle" style={{ width: "100%" }}>
              <Typography.Text strong>当前运行状态</Typography.Text>
              <Space wrap>
                <Tag color={systemConfig.im_gateway_mode === "wecom_direct" ? "gold" : "blue"}>网关模式：{systemConfig.im_gateway_mode}</Tag>
                <Tag color={systemConfig.wecom_enabled ? "green" : "default"}>企微直连：{systemConfig.wecom_enabled ? "已开启" : "已关闭"}</Tag>
                <Tag color={systemConfig.wecom_customer_welcome_enabled ? "green" : "default"}>
                  客户私聊欢迎：{systemConfig.wecom_customer_welcome_enabled ? "已开启" : "已关闭"}
                </Tag>
                <Tag color={systemConfig.wecom_group_mass_enabled ? "green" : "default"}>
                  需求播报群发：{systemConfig.wecom_group_mass_enabled ? "已开启" : "已关闭"}
                </Tag>
                <Tag color={systemConfig.use_mock_adapters ? "default" : "blue"}>
                  {systemConfig.use_mock_adapters ? "Mock 适配器" : "真实适配器"}
                </Tag>
              </Space>
              <Typography.Text type="secondary">
                环境：{systemConfig.environment} / API：{systemConfig.api_prefix}
              </Typography.Text>
              {systemConfig.im_gateway_mode === "wecom_direct" ? (
                <Typography.Text type="secondary">
                  当前欢迎链路已经改为“新客户添加后立即私聊欢迎”，群内新人欢迎已停用。
                </Typography.Text>
              ) : null}
            </Space>
          </Card>

          <Row gutter={16} align="top">
            <Col span={12}>
              <Card title="最近事件">
                <div style={scrollPanelStyle}>
                  <List
                    dataSource={recentEvents}
                    locale={{ emptyText: "暂无事件" }}
                    renderItem={(item) => (
                      <List.Item>
                        <Space direction="vertical" size={2} style={{ width: "100%" }}>
                          <Space wrap>
                            <Typography.Text strong>{formatEventLabel(item.event_type)}</Typography.Text>
                            {"status" in item.detail && typeof item.detail.status === "string" ? (
                              <Tag color={statusTagColor(item.detail.status)}>{formatTaskStatus(item.detail.status)}</Tag>
                            ) : null}
                          </Space>
                          <Typography.Text type="secondary">{item.created_at}</Typography.Text>
                          <Typography.Text type="secondary">{JSON.stringify(item.detail)}</Typography.Text>
                        </Space>
                      </List.Item>
                    )}
                  />
                </div>
              </Card>
            </Col>
            <Col span={12}>
              <Card title="欢迎任务观察">
                <div style={scrollPanelStyle}>
                  <List
                    dataSource={[...welcomeTasks].sort((left, right) => right.created_at.localeCompare(left.created_at)).slice(0, 6)}
                    locale={{ emptyText: "暂无欢迎任务" }}
                    renderItem={(item) => (
                      <List.Item>
                        <Space direction="vertical" size={2} style={{ width: "100%" }}>
                          <Space wrap>
                            <Typography.Text strong>{item.external_user_name}</Typography.Text>
                            <Tag color={statusTagColor(item.status)}>{formatTaskStatus(item.status)}</Tag>
                          </Space>
                          <Typography.Text type="secondary">员工 ID：{item.staff_user_id}</Typography.Text>
                          <Typography.Text type="secondary">客户 ID：{item.external_user_id}</Typography.Text>
                          <Typography.Text type="secondary">欢迎码：{item.welcome_code_present ? "已获取" : "缺失"}</Typography.Text>
                          {item.last_error ? <Typography.Text type="danger">失败原因：{item.last_error}</Typography.Text> : null}
                        </Space>
                      </List.Item>
                    )}
                  />
                </div>
              </Card>
            </Col>
          </Row>

          <Tabs
            items={[
              {
                key: "lead-board",
                label: "线索池",
                children: <LeadBoard leads={leads} onOpenMatches={openMatches} onQuickAdvance={handleQuickAdvance} />,
              },
              {
                key: "review-workbench",
                label: "人工复核",
                children: <ReviewWorkbench leads={leads} onSubmit={handleReviewSubmit} />,
              },
              {
                key: "match-workbench",
                label: "匹配工作台",
                children: <MatchWorkbench selectedLead={selectedLead} matches={matches} suppliers={suppliers} />,
              },
              {
                key: "bot-ops",
                label: "机器人运营台",
                children: (
                  <BotOpsWorkbench
                    overview={botOpsOverview}
                    leads={leads}
                    groups={groups}
                    groupDirectory={groupDirectory}
                    blacklistHits={blacklistHits}
                    welcomeTasks={welcomeTasks}
                    broadcasts={broadcasts}
                    publicDirectoryPreviewUrl={publicDirectoryPreviewUrl}
                    onCreateBroadcast={handleCreateBroadcast}
                    onRunScheduler={handleRunScheduler}
                    onCreateGroupDirectory={handleCreateGroupDirectory}
                    onUpdateGroupDirectory={handleUpdateGroupDirectory}
                    onDeleteGroupDirectory={handleDeleteGroupDirectory}
                  />
                ),
              },
            ]}
          />
        </Space>
      </Content>
    </Layout>
  );
}
