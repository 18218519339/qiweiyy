import { Alert, Button, Card, Col, Form, Input, InputNumber, List, Popconfirm, Row, Select, Space, Statistic, Switch, Table, Tag, Typography } from "antd";
import { useMemo, useState } from "react";
import type {
  BlacklistHitItem,
  BotOpsOverview,
  BroadcastTaskItem,
  GroupDirectoryEntryItem,
  GroupItem,
  LeadItem,
  WelcomeTaskItem,
} from "../types";
import { formatTaskStatus } from "../lib/display";

type GroupDirectoryFormValues = Omit<GroupDirectoryEntryItem, "entry_id">;

type Props = {
  overview: BotOpsOverview;
  leads: LeadItem[];
  groups: GroupItem[];
  groupDirectory: GroupDirectoryEntryItem[];
  blacklistHits: BlacklistHitItem[];
  welcomeTasks: WelcomeTaskItem[];
  broadcasts: BroadcastTaskItem[];
  publicDirectoryPreviewUrl: string | null;
  onCreateBroadcast: (payload: { lead_id: string; group_id: string }) => void;
  onRunScheduler: () => void;
  onCreateGroupDirectory: (payload: GroupDirectoryFormValues) => Promise<void> | void;
  onUpdateGroupDirectory: (entryId: string, payload: GroupDirectoryFormValues) => Promise<void> | void;
  onDeleteGroupDirectory: (entryId: string) => Promise<void> | void;
};

const listPanelStyle = {
  maxHeight: "min(42vh, 360px)",
  overflowY: "auto" as const,
  paddingRight: 8,
};

const tableScrollY = 320;

const defaultDirectoryFormValues: GroupDirectoryFormValues = {
  group_name: "",
  segment: "B",
  category_label: "",
  qr_code_url: "",
  sort_order: 100,
  is_enabled: true,
  notes: null,
};

function statusPriority(status: WelcomeTaskItem["status"]): number {
  if (status === "failed") return 0;
  if (status === "pending") return 1;
  if (status === "sent") return 2;
  return 3;
}

function statusColor(status: WelcomeTaskItem["status"]): string {
  if (status === "failed") return "red";
  if (status === "sent") return "green";
  if (status === "ignored") return "default";
  return "blue";
}

export default function BotOpsWorkbench({
  overview,
  leads,
  groups,
  groupDirectory,
  blacklistHits,
  welcomeTasks,
  broadcasts,
  publicDirectoryPreviewUrl,
  onCreateBroadcast,
  onRunScheduler,
  onCreateGroupDirectory,
  onUpdateGroupDirectory,
  onDeleteGroupDirectory,
}: Props) {
  const [leadId, setLeadId] = useState<string>();
  const [groupId, setGroupId] = useState<string>();
  const [editingEntryId, setEditingEntryId] = useState<string | null>(null);
  const [form] = Form.useForm<GroupDirectoryFormValues>();

  const broadcastableGroups = useMemo(() => groups.filter((item) => item.allow_broadcast && !item.qa_only), [groups]);
  const readyLeads = useMemo(() => leads.filter((item) => item.status !== "manual_review"), [leads]);
  const sortedWelcomeTasks = useMemo(
    () =>
      [...welcomeTasks].sort((left, right) => {
        const priorityDelta = statusPriority(left.status) - statusPriority(right.status);
        if (priorityDelta !== 0) return priorityDelta;
        return right.created_at.localeCompare(left.created_at);
      }),
    [welcomeTasks],
  );
  const sortedGroupDirectory = useMemo(
    () => [...groupDirectory].sort((left, right) => left.sort_order - right.sort_order || left.group_name.localeCompare(right.group_name)),
    [groupDirectory],
  );

  async function handleDirectorySubmit(values: GroupDirectoryFormValues) {
    const payload: GroupDirectoryFormValues = {
      ...values,
      notes: values.notes?.trim() ? values.notes.trim() : null,
    };
    if (editingEntryId) {
      await onUpdateGroupDirectory(editingEntryId, payload);
    } else {
      await onCreateGroupDirectory(payload);
    }
    form.resetFields();
    form.setFieldsValue(defaultDirectoryFormValues);
    setEditingEntryId(null);
  }

  function startEdit(entry: GroupDirectoryEntryItem) {
    setEditingEntryId(entry.entry_id);
    form.setFieldsValue({
      group_name: entry.group_name,
      segment: entry.segment,
      category_label: entry.category_label,
      qr_code_url: entry.qr_code_url,
      sort_order: entry.sort_order,
      is_enabled: entry.is_enabled,
      notes: entry.notes,
    });
  }

  function resetEditor() {
    form.resetFields();
    form.setFieldsValue(defaultDirectoryFormValues);
    setEditingEntryId(null);
  }

  return (
    <Space direction="vertical" size="large" style={{ width: "100%" }}>
      <Typography.Title level={4} style={{ margin: 0 }}>
        机器人运营台
      </Typography.Title>

      <Alert
        type="info"
        showIcon
        message="群内欢迎已停用，当前欢迎链路改为“加好友后私聊欢迎”"
        description="客户添加企微后，系统会立即发送一条私聊欢迎语，并引导访问群导航页查看各需求群二维码。群欢迎任务不再进入企微待确认群发。"
      />

      <Row gutter={16}>
        <Col span={4}>
          <Card>
            <Statistic title="FAQ 条目" value={overview.faq_count} />
          </Card>
        </Col>
        <Col span={5}>
          <Card>
            <Statistic title="活跃播报群" value={overview.active_groups} />
          </Card>
        </Col>
        <Col span={5}>
          <Card>
            <Statistic title="待审黑名单" value={overview.pending_blacklist_hits} />
          </Card>
        </Col>
        <Col span={5}>
          <Card>
            <Statistic title="待处理欢迎任务" value={overview.pending_welcome_tasks} />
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
              placeholder="选择播报群组"
              value={groupId}
              onChange={setGroupId}
              options={broadcastableGroups.map((item) => ({ value: item.group_id, label: item.group_name }))}
            />
          </div>
          <Button type="primary" disabled={!leadId || !groupId} onClick={() => leadId && groupId && onCreateBroadcast({ lead_id: leadId, group_id: groupId })}>
            创建 Markdown 播报
          </Button>
          <Button onClick={onRunScheduler}>执行定时播报</Button>
        </Space>
      </Card>

      <Row gutter={16} align="top">
        <Col span={12}>
          <Card title="播报群矩阵">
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
          <Card
            title="客户欢迎任务"
            extra={
              publicDirectoryPreviewUrl ? (
                <Button type="link" href={publicDirectoryPreviewUrl} target="_blank" rel="noreferrer">
                  预览群导航页
                </Button>
              ) : null
            }
          >
            <div style={listPanelStyle}>
              <List
                dataSource={sortedWelcomeTasks}
                locale={{ emptyText: "暂无客户欢迎任务" }}
                renderItem={(item) => (
                  <List.Item>
                    <Space direction="vertical" size={6} style={{ width: "100%" }}>
                      <Space wrap>
                        <Typography.Text strong>{item.external_user_name}</Typography.Text>
                        <Tag color={statusColor(item.status)}>{formatTaskStatus(item.status)}</Tag>
                        <Tag>{item.delivery_channel}</Tag>
                      </Space>
                      <Typography.Text type="secondary">{item.message_text}</Typography.Text>
                      <Typography.Text type="secondary">员工 ID：{item.staff_user_id}</Typography.Text>
                      <Typography.Text type="secondary">客户 ID：{item.external_user_id}</Typography.Text>
                      <Typography.Text type="secondary">导航页：{item.landing_page_url}</Typography.Text>
                      <Typography.Text type="secondary">欢迎码：{item.welcome_code_present ? "已获取" : "缺失"}</Typography.Text>
                      <Typography.Text type="secondary">创建时间：{item.created_at}</Typography.Text>
                      {item.last_error ? <Typography.Text type="danger">失败原因：{item.last_error}</Typography.Text> : null}
                    </Space>
                  </List.Item>
                )}
              />
            </div>
          </Card>
        </Col>
        <Col span={12}>
          <Card title="欢迎语预览">
            <Space direction="vertical" size={10} style={{ width: "100%" }}>
              <Typography.Text strong>当前首条欢迎语</Typography.Text>
              <Typography.Paragraph style={{ marginBottom: 0 }}>
                欢迎添加企业微信。我们整理了当前需求群导航页，您可以按品类查看对应群二维码并扫码进群：
                <br />
                {publicDirectoryPreviewUrl ?? "{landing_page_url}"}
              </Typography.Paragraph>
              <Typography.Text type="secondary">
                首版只发送一个总入口页，不在私聊里直接堆多个群二维码。
              </Typography.Text>
            </Space>
          </Card>
        </Col>
      </Row>

      <Row gutter={16} align="top">
        <Col span={14}>
          <Card title="群导航配置">
            <Table
              rowKey="entry_id"
              size="small"
              pagination={{ pageSize: 6 }}
              scroll={{ y: tableScrollY, x: "max-content" }}
              dataSource={sortedGroupDirectory}
              columns={[
                { title: "群名称", dataIndex: "group_name" },
                { title: "分组", dataIndex: "segment", render: (value: "B" | "C") => <Tag color={value === "B" ? "green" : "blue"}>{value}</Tag> },
                { title: "品类", dataIndex: "category_label" },
                { title: "排序", dataIndex: "sort_order" },
                { title: "状态", dataIndex: "is_enabled", render: (value: boolean) => <Tag color={value ? "green" : "default"}>{value ? "启用" : "停用"}</Tag> },
                {
                  title: "二维码",
                  dataIndex: "qr_code_url",
                  render: (value: string) => (
                    <Typography.Link href={value} target="_blank" rel="noreferrer">
                      查看图片
                    </Typography.Link>
                  ),
                },
                {
                  title: "操作",
                  render: (_, item: GroupDirectoryEntryItem) => (
                    <Space size="small">
                      <Button size="small" onClick={() => startEdit(item)}>
                        编辑
                      </Button>
                      <Popconfirm title="确认删除该群入口吗？" onConfirm={() => onDeleteGroupDirectory(item.entry_id)}>
                        <Button size="small" danger>
                          删除
                        </Button>
                      </Popconfirm>
                    </Space>
                  ),
                },
              ]}
            />
          </Card>
        </Col>
        <Col span={10}>
          <Card title={editingEntryId ? "编辑群入口" : "新增群入口"}>
            <Form<GroupDirectoryFormValues>
              form={form}
              layout="vertical"
              initialValues={defaultDirectoryFormValues}
              onFinish={(values) => void handleDirectorySubmit(values)}
            >
              <Form.Item label="群名称" name="group_name" rules={[{ required: true, message: "请输入群名称" }]}>
                <Input placeholder="例如：B端-CPU 服务器处理器需求群" />
              </Form.Item>
              <Row gutter={12}>
                <Col span={8}>
                  <Form.Item label="分组" name="segment" rules={[{ required: true, message: "请选择分组" }]}>
                    <Select options={[{ value: "B", label: "B端" }, { value: "C", label: "C端" }]} />
                  </Form.Item>
                </Col>
                <Col span={8}>
                  <Form.Item label="品类标签" name="category_label" rules={[{ required: true, message: "请输入品类标签" }]}>
                    <Input placeholder="CPU / GPU / 内存" />
                  </Form.Item>
                </Col>
                <Col span={8}>
                  <Form.Item label="排序" name="sort_order" rules={[{ required: true, message: "请输入排序" }]}>
                    <InputNumber min={0} style={{ width: "100%" }} />
                  </Form.Item>
                </Col>
              </Row>
              <Form.Item label="二维码图片 URL" name="qr_code_url" rules={[{ required: true, message: "请输入二维码图片地址" }]}>
                <Input placeholder="https://cdn.example.com/qr/b-cpu.png" />
              </Form.Item>
              <Form.Item label="备注" name="notes">
                <Input.TextArea rows={3} placeholder="用于说明适用场景，可选" />
              </Form.Item>
              <Form.Item label="启用状态" name="is_enabled" valuePropName="checked">
                <Switch checkedChildren="启用" unCheckedChildren="停用" />
              </Form.Item>
              <Space>
                <Button type="primary" htmlType="submit">
                  {editingEntryId ? "保存更新" : "新增入口"}
                </Button>
                <Button onClick={resetEditor}>重置</Button>
              </Space>
            </Form>
          </Card>
        </Col>
      </Row>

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
                  <Typography.Text type="secondary">{item.markdown}</Typography.Text>
                </Space>
              </List.Item>
            )}
          />
        </div>
      </Card>
    </Space>
  );
}
