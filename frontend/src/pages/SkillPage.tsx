import { Card, Table, Typography } from "antd";
import type { ColumnsType } from "antd/es/table";
import { useEffect, useMemo, useState } from "react";

import { fetchSkills } from "../api/skills";
import RiskBadge from "../components/RiskBadge";
import type { SkillItem } from "../types";

interface SkillViewRow {
  key: string;
  name: string;
  description: string;
  sqlTemplate: string;
  riskLevel?: string;
  usageCount?: number;
  createdAt?: string;
}

function translateSkillDescription(value: string): string {
  const normalized = value.trim();

  const mapping: Record<string, string> = {
    "Suggested template for weekly new users by channel.": "按渠道统计上周新增用户数的建议模板。",
    "Weekly new users by channel template": "按渠道统计上周新增用户数模板。",
    "Weekly paid conversion by channel template": "按渠道统计上周付费转化率模板。",
    "Monthly top GMV category template": "本月 GMV 最高商品类别模板。",
    "Suggested template for channel paid conversion analysis.": "渠道付费转化率分析建议模板。",
    "Suggested template for monthly top GMV category analysis.": "本月 GMV 最高商品类别分析建议模板。",
  };

  return mapping[normalized] || normalized;
}

function normalizeSkill(item: SkillItem, index: number): SkillViewRow {
  return {
    key: `${item.skill_name || item.name || index}`,
    name: String(item.skill_name || item.name || "-"),
    description: translateSkillDescription(String(item.skill_description || item.description || "-")),
    sqlTemplate: String(item.sql_template || item.template_text || "-"),
    riskLevel: item.risk_level ? String(item.risk_level) : undefined,
    usageCount: typeof item.usage_count === "number" ? item.usage_count : undefined,
    createdAt: item.created_at ? String(item.created_at) : undefined,
  };
}

export default function SkillPage() {
  const [rows, setRows] = useState<SkillViewRow[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    const load = async () => {
      setLoading(true);
      try {
        const data = await fetchSkills();
        setRows((data.items || []).map(normalizeSkill));
      } finally {
        setLoading(false);
      }
    };
    void load();
  }, []);

  const columns = useMemo<ColumnsType<SkillViewRow>>(
    () => [
      { title: "Skill 名称", dataIndex: "name", key: "name", width: 220 },
      {
        title: "说明",
        dataIndex: "description",
        key: "description",
        render: (value: string) => <Typography.Text>{value}</Typography.Text>,
      },
      {
        title: "SQL 模板",
        dataIndex: "sqlTemplate",
        key: "sqlTemplate",
        render: (value: string) => (
          <Typography.Paragraph ellipsis={{ rows: 3, expandable: true, symbol: "展开" }} copyable>
            {value}
          </Typography.Paragraph>
        ),
      },
      {
        title: "风险",
        dataIndex: "riskLevel",
        key: "riskLevel",
        width: 100,
        render: (value: string | undefined) => <RiskBadge riskLevel={value} />,
      },
      { title: "使用次数", dataIndex: "usageCount", key: "usageCount", width: 100 },
      { title: "创建时间", dataIndex: "createdAt", key: "createdAt", width: 180 },
    ],
    [],
  );

  return (
    <Card title="Skill 库">
      <Table rowKey="key" loading={loading} columns={columns} dataSource={rows} scroll={{ x: 1200 }} />
    </Card>
  );
}
