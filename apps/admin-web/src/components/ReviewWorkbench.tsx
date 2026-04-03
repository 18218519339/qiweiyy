import { Button, Card, Form, Input, Select, Space, Table, Tag, Typography } from "antd";
import type { ColumnsType } from "antd/es/table";
import type { LeadItem } from "../types";

type Props = {
  leads: LeadItem[];
  onSubmit: (lead: LeadItem, values: { assigned_to: string; category_code: string; priority: "A" | "B" | "C"; review_reason: string }) => void;
};

const reviewTableScrollY = 320;

export default function ReviewWorkbench({ leads, onSubmit }: Props) {
  const reviewQueue = leads.filter((lead) => lead.status === "manual_review");

  const columns: ColumnsType<LeadItem> = [
    { title: "线索编号", dataIndex: "lead_id", width: 170 },
    { title: "当前品类", dataIndex: "category_code", width: 100 },
    { title: "置信度", dataIndex: "confidence_score", width: 100 },
    { title: "完整度", dataIndex: "completeness_score", width: 100 },
    { title: "复核原因", dataIndex: "review_reason", width: 140, render: (value: string | null) => <Tag>{value ?? "待确认"}</Tag> },
    { title: "摘要", dataIndex: "summary", ellipsis: true },
  ];

  return (
    <Space direction="vertical" size="middle" style={{ width: "100%" }}>
      <Typography.Title level={4} style={{ margin: 0 }}>
        人工复核台
      </Typography.Title>
      <Table
        rowKey="lead_id"
        dataSource={reviewQueue}
        columns={columns}
        pagination={false}
        scroll={{ y: reviewTableScrollY, x: "max-content" }}
        locale={{ emptyText: "暂无待复核线索" }}
      />
      {reviewQueue.slice(0, 1).map((lead) => (
        <Card key={lead.lead_id} title={`快速复核: ${lead.lead_id}`}>
          <Form
            layout="vertical"
            initialValues={{
              assigned_to: "sales_triage_001",
              category_code: lead.category_code === "UNKNOWN" ? "CPU" : lead.category_code,
              priority: lead.priority,
              review_reason: lead.review_reason ?? "manual_checked",
            }}
            onFinish={(values) => onSubmit(lead, values)}
          >
            <Space align="start" wrap>
              <Form.Item label="品类归类" name="category_code">
                <Select style={{ width: 140 }} options={["CPU", "GPU", "MEM", "SVR", "ACC", "CHP"].map((value) => ({ value, label: value }))} />
              </Form.Item>
              <Form.Item label="优先级" name="priority">
                <Select style={{ width: 120 }} options={["A", "B", "C"].map((value) => ({ value, label: value }))} />
              </Form.Item>
              <Form.Item label="分配专员" name="assigned_to">
                <Input style={{ width: 180 }} />
              </Form.Item>
              <Form.Item label="复核备注" name="review_reason">
                <Input style={{ width: 220 }} />
              </Form.Item>
              <Form.Item label=" ">
                <Button type="primary" htmlType="submit">
                  提交复核
                </Button>
              </Form.Item>
            </Space>
          </Form>
        </Card>
      ))}
    </Space>
  );
}
