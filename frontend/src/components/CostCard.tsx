import { Card, Col, Row, Statistic } from "antd";

import type { CostInfo } from "../types";

interface CostCardProps {
  cost?: CostInfo | null;
}

export default function CostCard({ cost }: CostCardProps) {
  const current = cost || {
    llm_calls: 0,
    tool_calls: 0,
    estimated_tokens: 0,
    execution_time_ms: 0,
  };

  return (
    <Card title="成本统计">
      <Row gutter={[16, 16]}>
        <Col xs={12} md={6}>
          <Statistic title="LLM 调用次数" value={current.llm_calls} />
        </Col>
        <Col xs={12} md={6}>
          <Statistic title="工具调用次数" value={current.tool_calls} />
        </Col>
        <Col xs={12} md={6}>
          <Statistic title="预估 Tokens" value={current.estimated_tokens} />
        </Col>
        <Col xs={12} md={6}>
          <Statistic title="执行耗时(ms)" value={current.execution_time_ms} />
        </Col>
      </Row>
    </Card>
  );
}
