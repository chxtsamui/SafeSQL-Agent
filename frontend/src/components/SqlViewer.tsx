import { CopyOutlined } from "@ant-design/icons";
import { Button, Card, Space, Typography, message } from "antd";

import RiskBadge from "./RiskBadge";

interface SqlViewerProps {
  sql?: string | null;
  riskLevel?: string | null;
  status?: string;
}

export default function SqlViewer({ sql, riskLevel, status }: SqlViewerProps) {
  const handleCopy = async () => {
    if (!sql) {
      return;
    }
    await navigator.clipboard.writeText(sql);
    message.success("SQL 已复制");
  };

  return (
    <Card
      title="SQL 安全结果"
      extra={
        <Space>
          <RiskBadge riskLevel={riskLevel} />
          <Typography.Text type="secondary">{status || "-"}</Typography.Text>
          <Button icon={<CopyOutlined />} onClick={handleCopy} disabled={!sql}>
            复制 SQL
          </Button>
        </Space>
      }
    >
      <Typography.Paragraph type="secondary">
        当前展示的是后端最终返回的 SQL 草稿或执行 SQL。
      </Typography.Paragraph>
      <pre className="sql-block">{sql || "暂无 SQL"}</pre>
    </Card>
  );
}
