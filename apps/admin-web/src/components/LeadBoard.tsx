import { Button, Space, Table, Tag, Typography } from "antd";
import type { ColumnsType } from "antd/es/table";
import type { LeadItem } from "../types";
import { formatLeadStatus } from "../lib/display";

const statusColor: Record<string, string> = {
  pending_assignment: "orange",
  manual_review: "gold",
  assigned: "blue",
  contacted: "cyan",
  spec_confirmed: "purple",
  quoting: "geekblue",
  negotiating: "magenta",
  closed_won: "green",
  closed_lost: "red",
};

type Props = {
  leads: LeadItem[];
  onOpenMatches: (lead: LeadItem) => void;
  onQuickAdvance: (lead: LeadItem) => void;
};

const leadTableScrollY = 360;

export default function LeadBoard({ leads, onOpenMatches, onQuickAdvance }: Props) {
  const columns: ColumnsType<LeadItem> = [
    { title: "线索编号", dataIndex: "lead_id", width: 170 },
    { title: "品类", dataIndex: "category_code", width: 90 },
    {
      title: "优先级",
      dataIndex: "priority",
      width: 90,
      render: (value: string) => <Tag color={value === "A" ? "red" : value === "B" ? "blue" : "default"}>{value}</Tag>,
    },
    {
      title: "状态",
      dataIndex: "status",
      width: 130,
      render: (value: string) => <Tag color={statusColor[value] ?? "default"}>{formatLeadStatus(value)}</Tag>,
    },
    { title: "跟进人", dataIndex: "assigned_to", width: 150, render: (value: string | null) => value ?? "待分配" },
    { title: "匹配数", dataIndex: "match_count", width: 90 },
    { title: "摘要", dataIndex: "summary", ellipsis: true },
    {
      title: "操作",
      key: "actions",
      width: 220,
      render: (_, record) => (
        <Space>
          <Button size="small" onClick={() => onOpenMatches(record)}>
            看匹配
          </Button>
          <Button size="small" type="primary" onClick={() => onQuickAdvance(record)}>
            推进状态
          </Button>
        </Space>
      ),
    },
  ];

  return (
    <Space direction="vertical" size="middle" style={{ width: "100%" }}>
      <Typography.Title level={4} style={{ margin: 0 }}>
        线索池
      </Typography.Title>
      <Table rowKey="lead_id" dataSource={leads} columns={columns} pagination={{ pageSize: 8 }} scroll={{ y: leadTableScrollY, x: "max-content" }} />
    </Space>
  );
}
