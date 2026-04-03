import { useEffect, useState } from "react";
import { Card, Col, Layout, List, message, Row, Space, Statistic, Tabs, Tag, Typography } from "antd";
import BotOpsWorkbench from "../components/BotOpsWorkbench";
import LeadBoard from "../components/LeadBoard";
import MatchWorkbench from "../components/MatchWorkbench";
import ReviewWorkbench from "../components/ReviewWorkbench";
import {
  createBroadcastTask,
  fetchBlacklistHits,
  fetchBotOpsOverview,
  fetchBroadcastTasks,
  fetchDashboardSummary,
  fetchEvents,
  fetchGroups,
  fetchHealth,
  fetchLeadMatches,
  fetchLeads,
  fetchSuppliers,
  fetchSystemConfig,
  fetchWelcomeTasks,
  reviewLead,
  runDueScheduler,
  updateLeadStatus,
} from "../lib/api";
import { formatEventLabel, formatHealth, formatLeadStatus } from "../lib/display";
import type {
  BlacklistHitItem,
  BotOpsOverview,
  BroadcastTaskItem,
  DashboardSummary,
  EventItem,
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
  openclaw_enabled: false,
  openclaw_base_url: "",
  openclaw_outbound_enabled: false,
};

const scrollPanelStyle = {
  maxHeight: "min(42vh, 360px)",
  overflowY: "auto" as const,
  paddingRight: 8,
};

export default function Dashboard() {
  const [health, setHealth] = useState("loading");
  const [leads, setLeads] = useState<LeadItem[]>([]);
  const [events, setEvents] = useState<EventItem[]>([]);
  const [suppliers, setSuppliers] = useState<SupplierItem[]>([]);
  const [summary, setSummary] = useState<DashboardSummary>(initialSummary);
  const [selectedLead, setSelectedLead] = useState<LeadItem | null>(null);
  const [matches, setMatches] = useState<MatchItem[]>([]);
  const [groups, setGroups] = useState<GroupItem[]>([]);
  const [blacklistHits, setBlacklistHits] = useState<BlacklistHitItem[]>([]);
  const [welcomeTasks, setWelcomeTasks] = useState<WelcomeTaskItem[]>([]);
  const [broadcasts, setBroadcasts] = useState<BroadcastTaskItem[]>([]);
  const [botOpsOverview, setBotOpsOverview] = useState<BotOpsOverview>(initialBotOps);
  const [systemConfig, setSystemConfig] = useState<SystemConfigItem>(initialSystemConfig);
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
      blacklistData,
      welcomeData,
      broadcastData,
      botOpsData,
      systemConfigData,
    ] = await Promise.all([
      fetchHealth(),
      fetchLeads(),
      fetchEvents(),
      fetchSuppliers(),
      fetchDashboardSummary(),
      fetchGroups(),
      fetchBlacklistHits(),
      fetchWelcomeTasks(),
      fetchBroadcastTasks(),
      fetchBotOpsOverview(),
      fetchSystemConfig(),
    ]);

    setHealth(healthData.status);
    setLeads(leadsData.items);
    setEvents(eventsData.items);
    setSuppliers(suppliersData.items);
    setSummary(summaryData);
    setGroups(groupsData.items);
    setBlacklistHits(blacklistData.items);
    setWelcomeTasks(welcomeData.items);
    setBroadcasts(broadcastData.items);
    setBotOpsOverview(botOpsData);
    setSystemConfig(systemConfigData);

    if (selectedLead) {
      const refreshedLead = leadsData.items.find((item) => item.lead_id === selectedLead.lead_id) ?? null;
      setSelectedLead(refreshedLead);
    }
  }

  useEffect(() => {
    void loadDashboard();
  }, []);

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

  return (
    <Layout style={{ minHeight: "100vh", background: "#f5f7fa" }}>
      {contextHolder}
      <Header style={{ background: "#101828", display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <Typography.Title level={3} style={{ color: "#fff", margin: 0 }}>
          线索与机器人运营控制台
        </Typography.Title>
        <Tag color={health === "ok" ? "green" : "orange"}>{formatHealth(health)}</Tag>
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
            <Row gutter={16} align="top">
              <Col span={10}>
                <Space direction="vertical" style={{ width: "100%" }}>
                  <Typography.Text strong>当前运行模式</Typography.Text>
                  <Space wrap>
                    <Tag color={systemConfig.im_gateway_mode === "mock" ? "green" : "blue"}>
                      网关模式: {systemConfig.im_gateway_mode}
                    </Tag>
                    <Tag color={systemConfig.use_mock_adapters ? "green" : "gold"}>
                      {systemConfig.use_mock_adapters ? "Mock 适配器" : "Live 适配器"}
                    </Tag>
                    <Tag color={systemConfig.openclaw_enabled ? "gold" : "default"}>
                      {systemConfig.openclaw_enabled ? "OpenClaw 已开启" : "OpenClaw 已关闭"}
                    </Tag>
                    <Tag color={systemConfig.openclaw_outbound_enabled ? "gold" : "default"}>
                      {systemConfig.openclaw_outbound_enabled ? "OpenClaw 出站开启" : "OpenClaw 出站关闭"}
                    </Tag>
                  </Space>
                  <Typography.Text type="secondary">
                    环境: {systemConfig.environment} / API: {systemConfig.api_prefix}
                  </Typography.Text>
                  <Typography.Text strong>热门品类</Typography.Text>
                  <Space wrap>
                    {summary.top_categories.map((item) => (
                      <Tag key={item.category_code} color="blue">
                        {item.category_code} {item.count}
                      </Tag>
                    ))}
                    {summary.top_categories.length === 0 ? <Tag>暂无数据</Tag> : null}
                  </Space>
                </Space>
              </Col>
              <Col span={14}>
                <Space direction="vertical" style={{ width: "100%" }}>
                  <Typography.Text strong>最近事件</Typography.Text>
                  <div style={scrollPanelStyle}>
                    <List
                      size="small"
                      dataSource={recentEvents}
                      locale={{ emptyText: "暂无事件" }}
                      renderItem={(event) => (
                        <List.Item>
                          <Space direction="vertical" size={2} style={{ width: "100%" }}>
                            <Space wrap>
                              <Tag color="blue">{formatEventLabel(event.event_type)}</Tag>
                              <Typography.Text code>{event.source_message_id}</Typography.Text>
                            </Space>
                            <Typography.Text type="secondary">{event.created_at}</Typography.Text>
                          </Space>
                        </List.Item>
                      )}
                    />
                  </div>
                </Space>
              </Col>
            </Row>
          </Card>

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
                label: "机器人运营",
                children: (
                  <BotOpsWorkbench
                    overview={botOpsOverview}
                    leads={leads}
                    groups={groups}
                    blacklistHits={blacklistHits}
                    welcomeTasks={welcomeTasks}
                    broadcasts={broadcasts}
                    onCreateBroadcast={handleCreateBroadcast}
                    onRunScheduler={handleRunScheduler}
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
