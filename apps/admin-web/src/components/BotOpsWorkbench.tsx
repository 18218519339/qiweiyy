import { Button, Card, Col, Input, List, Row, Select, Space, Statistic, Table, Tag, Typography } from "antd";
import { useMemo, useState } from "react";
import type { BlacklistHitItem, BotOpsOverview, BroadcastTaskItem, GroupItem, LeadItem, WelcomeTaskItem } from "../types";
import { formatStageLabel, formatTaskStatus } from "../lib/display";

type Props = {
  overview: BotOpsOverview;
  leads: LeadItem[];
  groups: GroupItem[];
  blacklistHits: BlacklistHitItem[];
  welcomeTasks: WelcomeTaskItem[];
  broadcasts: BroadcastTaskItem[];
  onCreateBroadcast: (payload: { lead_id: string; group_id: string }) => void;
  onRunScheduler: () => void;
};

const listPanelStyle = {
  maxHeight: "min(42vh, 360px)",
  overflowY: "auto" as const,
  paddingRight: 8,
};

const tableScrollY = 320;

export default function BotOpsWorkbench({
  overview,
  leads,
  groups,
  blacklistHits,
  welcomeTasks,
  broadcasts,
  onCreateBroadcast,
  onRunScheduler,
}: Props) {
  const [leadId, setLeadId] = useState<string>();
  const [groupId, setGroupId] = useState<string>();

  const broadcastableGroups = useMemo(() => groups.filter((item) => item.allow_broadcast && !item.qa_only), [groups]);
  const readyLeads = useMemo(() => leads.filter((item) => item.status !== "manual_review"), [leads]);

  return (
    <Space direction="vertical" size="large" style={{ width: "100%" }}>
      <Typography.Title level={4} style={{ margin: 0 }}>
        机器人运营台
      </Typography.Title>

      <Row gutter={16}>
        <Col span={4}>
          <Card>
            <Statistic title="FAQ 条目" value={overview.faq_count} />
          </Card>
        </Col>
        <Col span={5}>
          <Card>
            <Statistic title="活跃群组" value={overview.active_groups} />
          </Card>
        </Col>
        <Col span={5}>
          <Card>
            <Statistic title="待审黑名单" value={overview.pending_blacklist_hits} />
          </Card>
        </Col>
        <Col span={5}>
          <Card>
            <Statistic title="待执行欢迎任务" value={overview.pending_welcome_tasks} />
          </Card>
        </Col>
        <Col span={5}>
          <Card>
            <Statistic title="已发送播报" value={overview.sent_broadcasts} />
          </Card>
        </Col>
      </Row>

      <Card title="需求播报">
        <Space align="end" wrap>
          <div>
            <Typography.Text>选择线索</Typography.Text>
            <Select
              style={{ width: 240, display: "block", marginTop: 8 }}
              placeholder="选择可播报线索"
              value={leadId}
              onChange={setLeadId}
              options={readyLeads.map((item) => ({ value: item.lead_id, label: `${item.lead_id} / ${item.summary}` }))}
            />
          </div>
          <div>
            <Typography.Text>目标群组</Typography.Text>
            <Select
              style={{ width: 220, display: "block", marginTop: 8 }}
              placeholder="选择群组"
              value={groupId}
              onChange={setGroupId}
              options={broadcastableGroups.map((item) => ({ value: item.group_id, label: item.group_name }))}
            />
          </div>
          <Button type="primary" disabled={!leadId || !groupId} onClick={() => leadId && groupId && onCreateBroadcast({ lead_id: leadId, group_id: groupId })}>
            发送 Markdown 播报
          </Button>
          <Button onClick={onRunScheduler}>执行到期任务</Button>
        </Space>
      </Card>

      <Row gutter={16} align="top">
        <Col span={12}>
          <Card title="群组矩阵">
            <Table
              rowKey="group_id"
              size="small"
              pagination={{ pageSize: 5 }}
              scroll={{ y: tableScrollY, x: "max-content" }}
              dataSource={groups}
              columns={[
                { title: "群组", dataIndex: "group_name" },
                { title: "品类", dataIndex: "category_codes", render: (value: string[]) => value.join(", ") },
                { title: "播报", dataIndex: "allow_broadcast", render: (value: boolean) => <Tag color={value ? "green" : "default"}>{value ? "允许" : "关闭"}</Tag> },
                { title: "模式", dataIndex: "qa_only", render: (value: boolean) => <Tag color={value ? "gold" : "blue"}>{value ? "问答" : "业务"}</Tag> },
              ]}
            />
          </Card>
        </Col>
        <Col span={12}>
          <Card title="黑名单命中">
            <div style={listPanelStyle}>
              <List
                dataSource={blacklistHits}
                locale={{ emptyText: "暂无黑名单命中" }}
                renderItem={(item) => (
                  <List.Item>
                    <Space direction="vertical" size={2}>
                      <Typography.Text strong>{item.rule_code}</Typography.Text>
                      <Typography.Text type="secondary">
                        {item.source_message_id} / {item.matched_text} / {item.reason}
                      </Typography.Text>
                      <Tag color="orange">{formatTaskStatus(item.status)}</Tag>
                    </Space>
                  </List.Item>
                )}
              />
            </div>
          </Card>
        </Col>
      </Row>

      <Row gutter={16} align="top">
        <Col span={12}>
          <Card title="欢迎任务">
            <div style={listPanelStyle}>
              <List
                dataSource={welcomeTasks}
                locale={{ emptyText: "暂无欢迎任务" }}
                renderItem={(item) => (
                  <List.Item>
                    <Space direction="vertical" size={2} style={{ width: "100%" }}>
                      <Space>
                        <Typography.Text strong>{item.member_name}</Typography.Text>
                        <Tag color={item.status === "sent" ? "green" : "blue"}>{formatStageLabel(item.stage)}</Tag>
                        <Tag>{formatTaskStatus(item.status)}</Tag>
                      </Space>
                      <Typography.Text type="secondary">{item.message_text}</Typography.Text>
                    </Space>
                  </List.Item>
                )}
              />
            </div>
          </Card>
        </Col>
        <Col span={12}>
          <Card title="播报记录">
            <div style={listPanelStyle}>
              <List
                dataSource={broadcasts}
                locale={{ emptyText: "暂无播报记录" }}
                renderItem={(item) => (
                  <List.Item>
                    <Space direction="vertical" size={2} style={{ width: "100%" }}>
                      <Space>
                        <Typography.Text strong>{item.task_id}</Typography.Text>
                        <Tag color={item.status === "sent" ? "green" : item.status === "blocked" ? "red" : "blue"}>{formatTaskStatus(item.status)}</Tag>
                      </Space>
                      <Typography.Text type="secondary">
                        {item.lead_id} {"->"} {item.group_id}
                      </Typography.Text>
                      <Input.TextArea value={item.markdown} autoSize={{ minRows: 3, maxRows: 6 }} readOnly />
                    </Space>
                  </List.Item>
                )}
              />
            </div>
          </Card>
        </Col>
      </Row>
    </Space>
  );
}
