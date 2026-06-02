# SafeSQL-Agent 架构说明

## 系统架构

`SafeSQL-Agent` 由前端控制台、FastAPI 后端、LangGraph 工作流、SQL Guard、安全审批链路、MCP 服务和 MySQL 数据层组成。

整体链路如下：

```text
User
 ↓
React Console
 ↓
FastAPI API
 ↓
JWT / RBAC
 ↓
LangGraph Workflow
 ├─ Query Planner Agent
 ├─ SQL Safety Executor Agent
 └─ Report & Skill Memory Agent
 ↓
SQL Guard
 ↓
Database MCP / AuditSkill MCP
 ↓
MySQL / Audit Logs / Skill Templates
```

## 请求流程

### 1. 用户查询

- 用户在前端输入自然语言问题
- 前端调用 `POST /api/query`
- 后端先完成 JWT 鉴权与角色识别

### 2. LangGraph 工作流

- Query Planner Agent 生成结构化计划
- SQL Safety Executor Agent 生成 SQL 草稿并进行安全校验
- Report & Skill Memory Agent 生成报告并写审计日志

### 3. 风险分流

- `low`：直接只读执行
- `medium`：进入审批流
- `high`：直接拒绝

### 4. 执行与回写

- 只读查询优先通过 Database MCP 执行
- 审计与 Skill 优先通过 AuditSkill MCP 写入
- MCP 不可用时 fallback 到本地服务层

## LangGraph 工作流

工作流状态中至少维护以下字段：

- `task_id`
- `question`
- `user`
- `plan`
- `generated_sql`
- `final_sql`
- `safety_result`
- `risk_level`
- `status`
- `query_result`
- `report`
- `agent_trace`
- `cost`
- `mcp_status`
- `error`

流程如下：

```text
question + user
  -> planner_node
  -> executor_node
  -> report_node
  -> final response
```

## MCP 调用流程

### Database MCP

主要负责：

- schema 获取
- SQL dry run
- explain
- 只读 SQL 执行

注意：

- MCP 不能绕过 SQL Guard
- 所有 SQL 在进入 MCP 前已经过安全检查
- MCP 内部也会再次限制只允许 `SELECT`

### AuditSkill MCP

主要负责：

- 审计日志记录
- 成本统计记录
- Skill 模板记录
- 审批状态查询

## fallback 设计

为避免 MCP 未启动时系统不可用，后端采用：

- `MCP 优先`
- `失败自动 fallback 到本地服务`

并在返回结果中记录：

- `database_mcp = used / fallback / unavailable`
- `audit_skill_mcp = used / fallback / unavailable`
