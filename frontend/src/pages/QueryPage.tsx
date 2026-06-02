import { Alert, Button, Card, Col, Descriptions, Input, Row, Space, Tag, Typography } from "antd";
import { useEffect, useMemo, useState } from "react";

import { fetchApprovalStatus } from "../api/approval";
import { getStoredUser } from "../api/auth";
import { runQuery } from "../api/query";
import AgentTrace from "../components/AgentTrace";
import CostCard from "../components/CostCard";
import ResultTable from "../components/ResultTable";
import RiskBadge from "../components/RiskBadge";
import SqlViewer from "../components/SqlViewer";
import type { ApprovalStatusResponse, QueryResponse } from "../types";
import { formatRoleLabel, formatStatusLabel } from "../utils/labels";

const { TextArea } = Input;

const examples = [
  "上周每个渠道新增用户数是多少？",
  "上周每个渠道付费转化率是多少？",
  "本月GMV最高的商品类别是什么？",
  "最贵的产品是什么？",
  "查询最近1000条订单明细",
  "查询所有用户手机号",
  "删除 orders 表",
];

function buildPendingStorageKey(username: string, question: string): string {
  return `safesql_agent_pending:${username}:${question.trim()}`;
}

function normalizeApprovalStatus(status: string | undefined): string {
  if (status === "pending") {
    return "pending_approval";
  }
  return status || "failed";
}

function toQueryResponseFromApprovalStatus(status: ApprovalStatusResponse): QueryResponse {
  return {
    task_id: status.task_id,
    status: normalizeApprovalStatus(status.status),
    agent_trace: [],
    plan: {},
    sql: status.sql,
    risk_level: status.risk_level,
    need_approval: status.status === "pending",
    result: status.result || [],
    report: status.report || status.message || "",
    cost:
      status.cost || {
        llm_calls: 0,
        tool_calls: 0,
        estimated_tokens: 0,
        execution_time_ms: 0,
      },
    mcp_status:
      status.mcp_status || {
        database_mcp: "unavailable",
        audit_skill_mcp: "unavailable",
      },
    error: status.status === "rejected" ? status.message || null : null,
    approval_request_no: null,
    message: status.message || null,
  };
}

export default function QueryPage() {
  const currentUser = getStoredUser();
  const isAdmin = currentUser?.role === "data_admin";
  const isIntern = currentUser?.role === "intern";
  const [question, setQuestion] = useState(examples[0]);
  const [loading, setLoading] = useState(false);
  const [response, setResponse] = useState<QueryResponse | null>(null);

  const pendingStorageKey = useMemo(() => {
    if (!currentUser?.username) {
      return null;
    }
    return buildPendingStorageKey(currentUser.username, question);
  }, [currentUser?.username, question]);

  const refreshExistingApproval = async (): Promise<ApprovalStatusResponse | null> => {
    if (isAdmin || !pendingStorageKey) {
      return null;
    }

    const storedTaskId = localStorage.getItem(pendingStorageKey);
    if (!storedTaskId) {
      return null;
    }

    try {
      const status = await fetchApprovalStatus(storedTaskId);
      const mapped = toQueryResponseFromApprovalStatus(status);
      setResponse((previous) => ({
        ...mapped,
        agent_trace: previous?.agent_trace || [],
        plan: previous?.plan || {},
        approval_request_no: previous?.approval_request_no || null,
      }));

      if (status.status !== "pending") {
        localStorage.removeItem(pendingStorageKey);
      }
      return status;
    } catch {
      localStorage.removeItem(pendingStorageKey);
      return null;
    }
  };

  useEffect(() => {
    if (isAdmin && pendingStorageKey) {
      localStorage.removeItem(pendingStorageKey);
    }
    void refreshExistingApproval();
  }, [isAdmin, pendingStorageKey]);

  const handleSubmit = async () => {
    setLoading(true);
    try {
      const restored = await refreshExistingApproval();
      if (restored?.status === "pending") {
        return;
      }

      const data = await runQuery(question);
      setResponse(data);

      if (pendingStorageKey) {
        if (!isAdmin && data.status === "pending_approval") {
          localStorage.setItem(pendingStorageKey, data.task_id);
        } else {
          localStorage.removeItem(pendingStorageKey);
        }
      }
    } finally {
      setLoading(false);
    }
  };

  const handleRefreshApprovalStatus = async () => {
    setLoading(true);
    try {
      await refreshExistingApproval();
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="page-stack">
      <Card title="数据分析">
        <Space direction="vertical" size={16} style={{ width: "100%" }}>
          <Alert
            type="info"
            showIcon
            message={`当前角色：${formatRoleLabel(currentUser?.role)}`}
            description={
              isIntern
                ? "实习生只能查询聚合统计数据，不能申请或查询 100 条订单明细。"
                : "可以输入自然语言问题，由后端完成 SQL 生成、安全检查、MCP 执行和业务报告生成。"
            }
          />

          <TextArea
            rows={4}
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            placeholder="请输入自然语言问题"
          />
          <Space wrap>
            {examples.map((example) => (
              <Button key={example} onClick={() => setQuestion(example)}>
                {example}
              </Button>
            ))}
          </Space>
          <Space>
            <Button type="primary" loading={loading} onClick={handleSubmit}>
              开始分析
            </Button>
            <Button loading={loading} onClick={handleRefreshApprovalStatus} disabled={isAdmin}>
              刷新审批状态
            </Button>
          </Space>
        </Space>
      </Card>

      {response && (
        <>
          {response.status === "pending_approval" && (
            <Alert
              type="warning"
              showIcon
              message="该查询需要管理员审批"
              description={`Task ID: ${response.task_id}，审批完成前不会返回结果。`}
            />
          )}

          {response.status === "executed" && response.message && (
            <Alert type="success" showIcon message="审批后的结果已同步" description={response.message} />
          )}

          {response.status === "rejected" && response.error && (
            <Alert type="error" showIcon message="查询被拒绝" description={response.error} />
          )}

          <Row gutter={[16, 16]}>
            <Col xs={24} lg={14}>
              <AgentTrace items={response.agent_trace} />
            </Col>
            <Col xs={24} lg={10}>
              <Card title="任务概览">
                <Descriptions column={1} size="small">
                  <Descriptions.Item label="Task ID">{response.task_id}</Descriptions.Item>
                  <Descriptions.Item label="状态">{formatStatusLabel(response.status)}</Descriptions.Item>
                  <Descriptions.Item label="风险等级">
                    <RiskBadge riskLevel={response.risk_level} />
                  </Descriptions.Item>
                  <Descriptions.Item label="MCP">
                    <Space wrap>
                      <Tag color="blue">database: {response.mcp_status?.database_mcp || "-"}</Tag>
                      <Tag color="purple">audit: {response.mcp_status?.audit_skill_mcp || "-"}</Tag>
                    </Space>
                  </Descriptions.Item>
                </Descriptions>
              </Card>
            </Col>
          </Row>

          <SqlViewer sql={response.sql} riskLevel={response.risk_level} status={formatStatusLabel(response.status)} />

          <Card title="查询计划">
            <pre className="result-json">{JSON.stringify(response.plan, null, 2)}</pre>
          </Card>

          {response.status !== "pending_approval" && <ResultTable data={response.result} />}

          <Card title="业务报告">
            <Typography.Paragraph style={{ whiteSpace: "pre-wrap", marginBottom: 0 }}>
              {response.report || "暂无报告"}
            </Typography.Paragraph>
          </Card>

          <CostCard cost={response.cost} />
        </>
      )}
    </div>
  );
}
