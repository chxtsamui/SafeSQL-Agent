import { Tag } from "antd";
import { formatRiskLabel } from "../utils/labels";

interface RiskBadgeProps {
  riskLevel?: string | null;
}

const colorMap: Record<string, string> = {
  low: "green",
  medium: "orange",
  high: "red",
};

export default function RiskBadge({ riskLevel }: RiskBadgeProps) {
  const normalized = (riskLevel || "unknown").toLowerCase();
  return <Tag color={colorMap[normalized] || "default"}>{formatRiskLabel(normalized)}</Tag>;
}
