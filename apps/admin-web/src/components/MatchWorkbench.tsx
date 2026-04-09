import { Card, List, Progress, Space, Table, Tag, Typography } from "antd";
import type { LeadItem, MatchItem, SupplierItem } from "../types";
import { formatScoreLabel } from "../lib/display";

type Props = {
  selectedLead: LeadItem | null;
  matches: MatchItem[];
  suppliers: SupplierItem[];
};

const scrollPanelStyle = {
  maxHeight: "min(42vh, 360px)",
  overflowY: "auto" as const,
  paddingRight: 8,
};

const supplierTableScrollY = 320;

export default function MatchWorkbench({ selectedLead, matches, suppliers }: Props) {
  return (
    <Space direction="vertical" size="middle" style={{ width: "100%" }}>
      <Typography.Title level={4} style={{ margin: 0 }}>
        匹配工作台
      </Typography.Title>
      <Card>
        <Space direction="vertical">
          <Typography.Text strong>当前线索</Typography.Text>
          <Typography.Text>{selectedLead ? `${selectedLead.lead_id} / ${selectedLead.summary}` : "点击线索池中的“看匹配”查看推荐结果。"}</Typography.Text>
        </Space>
      </Card>

      <Card title="推荐供应商">
        <div style={scrollPanelStyle}>
          <List
            dataSource={matches}
            locale={{ emptyText: "暂无匹配结果" }}
            renderItem={(item) => (
              <List.Item>
                <Space direction="vertical" style={{ width: "100%" }}>
                  <Space>
                    <Typography.Text strong>{item.supplier_code}</Typography.Text>
                    <Typography.Text>{item.supplier_name}</Typography.Text>
                    <Tag color={item.score_label === "high" ? "green" : item.score_label === "medium" ? "blue" : "default"}>{formatScoreLabel(item.score_label)}</Tag>
                    <Tag>{item.credit_level}</Tag>
                  </Space>
                  <Progress percent={item.score} size="small" />
                  <Typography.Text type="secondary">{item.reasons.join(" / ")}</Typography.Text>
                </Space>
              </List.Item>
            )}
          />
        </div>
      </Card>

      <Card title="供应商档案">
        <Table
          rowKey="supplier_id"
          dataSource={suppliers}
          pagination={{ pageSize: 5 }}
          scroll={{ y: supplierTableScrollY, x: "max-content" }}
          columns={[
            { title: "供应商编码", dataIndex: "supplier_code", width: 170 },
            { title: "名称", dataIndex: "supplier_name", width: 180 },
            { title: "品类", dataIndex: "category_codes", render: (value: string[]) => value.join(", ") },
            { title: "区域", dataIndex: "regions", render: (value: string[]) => value.join(", ") },
            { title: "等级", dataIndex: "credit_level", width: 80 },
            { title: "响应时效", dataIndex: "response_eta_hours", width: 100, render: (value: number) => `${value} 小时` },
          ]}
        />
      </Card>
    </Space>
  );
}
