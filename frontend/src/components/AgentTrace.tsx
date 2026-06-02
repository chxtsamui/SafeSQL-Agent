import { Card, Empty, Timeline, Typography } from "antd";

import type { AgentTraceItem } from "../types";

interface AgentTraceProps {
  items: AgentTraceItem[];
}

function getColor(status: string): string {
  if (status === "success") {
    return "green";
  }
  if (status === "rejected" || status === "failed") {
    return "red";
  }
  if (status === "pending_approval") {
    return "orange";
  }
  return "blue";
}

export default function AgentTrace({ items }: AgentTraceProps) {
  return (
    <Card title="Agent 执行链路">
      {items.length === 0 ? (
        <Empty description="暂无执行记录" />
      ) : (
        <Timeline
          items={items.map((item) => ({
            color: getColor(item.status),
            children: (
              <>
                <Typography.Text strong>{item.agent}</Typography.Text>
                <br />
                <Typography.Text type="secondary">{item.message}</Typography.Text>
              </>
            ),
          }))}
        />
      )}
    </Card>
  );
}
