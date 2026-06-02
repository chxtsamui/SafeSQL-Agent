import { EyeOutlined } from "@ant-design/icons";
import { Button, Card, Modal, Space, Table, Tag, Typography } from "antd";
import type { ColumnsType } from "antd/es/table";
import { useEffect, useMemo, useState } from "react";

import { fetchAuditLogs } from "../api/audit";
import RiskBadge from "../components/RiskBadge";
import type { AuditLogItem } from "../types";
import { formatRoleLabel } from "../utils/labels";

export default function AuditPage() {
  const [items, setItems] = useState<AuditLogItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [sqlModal, setSqlModal] = useState<string | null>(null);

  useEffect(() => {
    const load = async () => {
      setLoading(true);
      try {
        const data = await fetchAuditLogs();
        setItems(data.items);
      } finally {
        setLoading(false);
      }
    };
    void load();
  }, []);

  const columns = useMemo<ColumnsType<AuditLogItem>>(
    () => [
      { title: "时间", dataIndex: "created_at", key: "created_at", width: 180 },
      { title: "用户", dataIndex: "username", key: "username", width: 100 },
      {
        title: "角色",
        dataIndex: "role",
        key: "role",
        width: 150,
        render: (value: string) => formatRoleLabel(value),
      },
      {
        title: "问题",
        dataIndex: "question",
        key: "question",
        render: (value: string | null) => <Typography.Text>{value || "-"}</Typography.Text>,
      },
      {
        title: "SQL",
        dataIndex: "generated_sql",
        key: "generated_sql",
        width: 280,
        render: (value: string) => (
          <Space>
            <Typography.Paragraph ellipsis={{ rows: 2, tooltip: value }} style={{ marginBottom: 0, maxWidth: 220 }}>
              {value}
            </Typography.Paragraph>
            <Button size="small" icon={<EyeOutlined />} onClick={() => setSqlModal(value)}>
              查看
            </Button>
          </Space>
        ),
      },
      {
        title: "风险",
        dataIndex: "risk_level",
        key: "risk_level",
        width: 100,
        render: (value: string) => <RiskBadge riskLevel={value} />,
      },
      {
        title: "允许",
        dataIndex: "allowed",
        key: "allowed",
        width: 90,
        render: (value: boolean) => <Tag color={value ? "green" : "red"}>{value ? "是" : "否"}</Tag>,
      },
      {
        title: "待审批",
        dataIndex: "need_approval",
        key: "need_approval",
        width: 100,
        render: (value: boolean) => <Tag color={value ? "orange" : "default"}>{value ? "是" : "否"}</Tag>,
      },
      { title: "审批人", dataIndex: "approved_by", key: "approved_by", width: 120 },
      {
        title: "拒绝原因",
        dataIndex: "reject_reason",
        key: "reject_reason",
        render: (value: string | null) => <Typography.Text>{value || "-"}</Typography.Text>,
      },
      { title: "LLM", dataIndex: "llm_calls", key: "llm_calls", width: 80 },
      { title: "Tool", dataIndex: "tool_calls", key: "tool_calls", width: 80 },
      { title: "Tokens", dataIndex: "estimated_tokens", key: "estimated_tokens", width: 100 },
      { title: "耗时(ms)", dataIndex: "execution_time_ms", key: "execution_time_ms", width: 110 },
    ],
    [],
  );

  return (
    <>
      <Card title="审计日志">
        <Table rowKey="task_id" loading={loading} columns={columns} dataSource={items} scroll={{ x: 1700 }} />
      </Card>
      <Modal open={Boolean(sqlModal)} title="完整 SQL" footer={null} onCancel={() => setSqlModal(null)} width={760}>
        <pre className="sql-block">{sqlModal || ""}</pre>
      </Modal>
    </>
  );
}
