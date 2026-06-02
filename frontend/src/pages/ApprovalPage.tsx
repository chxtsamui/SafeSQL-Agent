import { CheckOutlined, CloseOutlined } from "@ant-design/icons";
import { Alert, Button, Card, Input, Space, Table, Typography } from "antd";
import type { ColumnsType } from "antd/es/table";
import { useEffect, useMemo, useState } from "react";

import { fetchApprovals, submitApproval } from "../api/approval";
import { getStoredUser } from "../api/auth";
import ResultTable from "../components/ResultTable";
import RiskBadge from "../components/RiskBadge";
import SqlViewer from "../components/SqlViewer";
import type { ApprovalActionResponse, ApprovalItem } from "../types";
import { formatRoleLabel, formatStatusLabel } from "../utils/labels";

export default function ApprovalPage() {
  const currentUser = getStoredUser();
  const isAdmin = currentUser?.role === "data_admin";
  const [items, setItems] = useState<ApprovalItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [comments, setComments] = useState<Record<string, string>>({});
  const [actionResult, setActionResult] = useState<ApprovalActionResponse | null>(null);

  const loadApprovals = async () => {
    if (!isAdmin) {
      setItems([]);
      return;
    }

    setLoading(true);
    try {
      const data = await fetchApprovals();
      setItems(data.items);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (!isAdmin) {
      return;
    }
    void loadApprovals();
  }, [isAdmin]);

  const handleAction = async (taskId: string, approved: boolean) => {
    const data = await submitApproval(taskId, {
      approved,
      comment: comments[taskId] || (approved ? "允许执行该只读查询" : "拒绝执行"),
    });
    setActionResult(data);
    await loadApprovals();
  };

  const columns = useMemo<ColumnsType<ApprovalItem>>(
    () => [
      { title: "Task ID", dataIndex: "task_id", key: "task_id", width: 180 },
      { title: "用户", dataIndex: "username", key: "username", width: 100 },
      {
        title: "角色",
        dataIndex: "role",
        key: "role",
        width: 150,
        render: (value: string | null | undefined) => formatRoleLabel(value),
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
        render: (value: string) => (
          <Typography.Paragraph ellipsis={{ rows: 2, expandable: true, symbol: "展开" }} copyable>
            {value}
          </Typography.Paragraph>
        ),
      },
      {
        title: "风险",
        dataIndex: "risk_level",
        key: "risk_level",
        width: 100,
        render: (value: string | null) => <RiskBadge riskLevel={value} />,
      },
      {
        title: "原因",
        dataIndex: "reason",
        key: "reason",
        render: (value: string | null) => <Typography.Text>{value || "-"}</Typography.Text>,
      },
      {
        title: "状态",
        dataIndex: "status",
        key: "status",
        width: 100,
        render: (value: string) => formatStatusLabel(value),
      },
      { title: "创建时间", dataIndex: "created_at", key: "created_at", width: 180 },
      {
        title: "审批备注",
        key: "comment",
        width: 220,
        render: (_, record) => (
          <Input
            placeholder="请输入审批备注"
            value={comments[record.task_id]}
            onChange={(event) =>
              setComments((previous) => ({
                ...previous,
                [record.task_id]: event.target.value,
              }))
            }
          />
        ),
      },
      {
        title: "操作",
        key: "actions",
        width: 180,
        render: (_, record) => (
          <Space>
            <Button type="primary" icon={<CheckOutlined />} onClick={() => void handleAction(record.task_id, true)}>
              批准
            </Button>
            <Button danger icon={<CloseOutlined />} onClick={() => void handleAction(record.task_id, false)}>
              拒绝
            </Button>
          </Space>
        ),
      },
    ],
    [comments],
  );

  if (!isAdmin) {
    return <Alert type="warning" showIcon message="当前角色无审批权限" />;
  }

  return (
    <div className="page-stack">
      <Card title="审批中心">
        <Table rowKey="task_id" loading={loading} columns={columns} dataSource={items} scroll={{ x: 1600 }} />
      </Card>

      {actionResult && (
        <Card title="最近一次审批结果">
          <Space direction="vertical" size={16} style={{ width: "100%" }}>
            <Alert
              type={actionResult.approved ? "success" : "info"}
              showIcon
              message={actionResult.message}
              description={`Task ID: ${actionResult.task_id}，状态：${formatStatusLabel(actionResult.status)}`}
            />
            {actionResult.sql && <SqlViewer sql={actionResult.sql} status={formatStatusLabel(actionResult.status)} />}
            {actionResult.result && actionResult.result.length > 0 && <ResultTable data={actionResult.result} />}
            {actionResult.report && (
              <Card size="small" title="审批执行报告">
                <Typography.Paragraph style={{ whiteSpace: "pre-wrap", marginBottom: 0 }}>
                  {actionResult.report}
                </Typography.Paragraph>
              </Card>
            )}
          </Space>
        </Card>
      )}
    </div>
  );
}
