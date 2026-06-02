export interface UserInfo {
  username: string;
  role: string;
  department: string;
}

export interface LoginPayload {
  username: string;
  password: string;
}

export interface LoginResponse {
  access_token: string;
  token_type: string;
  user: UserInfo;
}

export interface AgentTraceItem {
  agent: string;
  status: string;
  message: string;
}

export interface QueryPlan {
  intent?: string;
  metrics?: string[];
  tables?: string[];
  time_range?: string;
  query_type?: string;
  use_skill?: string;
  [key: string]: unknown;
}

export interface CostInfo {
  llm_calls: number;
  tool_calls: number;
  estimated_tokens: number;
  execution_time_ms: number;
}

export interface MCPStatus {
  database_mcp?: string;
  audit_skill_mcp?: string;
}

export interface QueryResponse {
  task_id: string;
  status: string;
  agent_trace: AgentTraceItem[];
  plan: QueryPlan;
  sql?: string | null;
  risk_level?: string | null;
  need_approval?: boolean;
  result: Array<Record<string, unknown>>;
  report: string;
  cost: CostInfo;
  mcp_status: MCPStatus;
  error?: string | null;
  approval_request_no?: string | null;
  message?: string | null;
}

export interface ApprovalItem {
  task_id: string;
  username: string;
  role?: string | null;
  question?: string | null;
  generated_sql: string;
  risk_level?: string | null;
  reason?: string | null;
  status: string;
  created_at: string;
}

export interface ApprovalListResponse {
  items: ApprovalItem[];
}

export interface ApprovalActionPayload {
  approved: boolean;
  comment?: string;
}

export interface ApprovalActionResponse {
  task_id: string;
  status: string;
  approved: boolean;
  approved_by: string;
  sql?: string | null;
  result?: Array<Record<string, unknown>> | null;
  report?: string | null;
  mcp_status?: MCPStatus | null;
  cost?: CostInfo | null;
  comment?: string | null;
  message: string;
}

export interface ApprovalStatusResponse {
  task_id: string;
  status: string;
  question?: string | null;
  sql?: string | null;
  risk_level?: string | null;
  approved_by?: string | null;
  comment?: string | null;
  result?: Array<Record<string, unknown>> | null;
  report?: string | null;
  mcp_status?: MCPStatus | null;
  cost?: CostInfo | null;
  message?: string | null;
}

export interface AuditLogItem {
  task_id: string;
  username: string;
  role: string;
  question?: string | null;
  generated_sql: string;
  risk_level: string;
  allowed: boolean;
  need_approval: boolean;
  approved_by?: string | null;
  reject_reason?: string | null;
  llm_calls: number;
  tool_calls: number;
  estimated_tokens: number;
  execution_time_ms: number;
  created_at: string;
}

export interface AuditLogListResponse {
  items: AuditLogItem[];
}

export interface SkillItem {
  skill_name?: string;
  name?: string;
  skill_description?: string;
  description?: string;
  sql_template?: string;
  template_text?: string;
  risk_level?: string;
  usage_count?: number;
  created_at?: string;
  [key: string]: unknown;
}

export interface SkillListResponse {
  items: SkillItem[];
}
