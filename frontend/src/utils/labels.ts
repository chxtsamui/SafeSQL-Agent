export function formatRoleLabel(role?: string | null): string {
  switch (role) {
    case "intern":
      return "实习生";
    case "business_analyst":
      return "业务分析师";
    case "data_admin":
      return "数据管理员";
    default:
      return role || "-";
  }
}

export function formatStatusLabel(status?: string | null): string {
  switch (status) {
    case "success":
      return "成功";
    case "failed":
      return "失败";
    case "rejected":
      return "已拒绝";
    case "pending":
    case "pending_approval":
      return "待审批";
    case "executed":
      return "已执行";
    default:
      return status || "-";
  }
}

export function formatRiskLabel(risk?: string | null): string {
  switch ((risk || "").toLowerCase()) {
    case "low":
      return "低风险";
    case "medium":
      return "中风险";
    case "high":
      return "高风险";
    default:
      return risk || "未知";
  }
}
