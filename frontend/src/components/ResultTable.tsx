import { Card, Empty, Table, Typography } from "antd";
import type { ColumnsType } from "antd/es/table";

interface ResultTableProps {
  data?: Array<Record<string, unknown>> | null;
}

function stringifyValue(value: unknown): string {
  if (value === null || value === undefined) {
    return "-";
  }
  if (typeof value === "object") {
    return JSON.stringify(value);
  }
  return String(value);
}

export default function ResultTable({ data }: ResultTableProps) {
  const rows = Array.isArray(data) ? data : [];

  if (rows.length === 0) {
    return (
      <Card title="查询结果">
        <Empty description="暂无结果数据" />
      </Card>
    );
  }

  const keys = Array.from(
    rows.reduce((set, row) => {
      Object.keys(row).forEach((key) => set.add(key));
      return set;
    }, new Set<string>()),
  );

  const columns: ColumnsType<Record<string, unknown>> = keys.map((key) => ({
    title: key,
    dataIndex: key,
    key,
    render: (value: unknown) => (
      <Typography.Text style={{ whiteSpace: "pre-wrap" }}>{stringifyValue(value)}</Typography.Text>
    ),
  }));

  const dataSource = rows.map((row, index) => ({
    __rowKey: `${index}-${JSON.stringify(row)}`,
    ...row,
  }));

  return (
    <Card title="查询结果">
      <Table rowKey="__rowKey" columns={columns} dataSource={dataSource} pagination={{ pageSize: 8 }} scroll={{ x: true }} />
    </Card>
  );
}
