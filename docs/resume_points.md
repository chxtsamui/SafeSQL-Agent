# SafeSQL-Agent 简历亮点

## 中文简历写法

### 项目名称

SafeSQL-Agent：企业级安全数据分析多智能体平台

### 简历描述版本 1

- 基于 LangGraph 构建 Query Planner、SQL Safety Executor、Report & Skill Memory 三智能体工作流，实现自然语言到 SQL、权限校验、审批执行和数据报告生成。
- 设计 SQL Guard 与 RBAC 权限体系，支持 intern、business_analyst、data_admin 三类角色，对敏感字段、危险 SQL 和大范围明细查询进行分级拦截与审批。
- 基于 MCP 封装 Database 与 AuditSkill 工具服务，实现数据库只读执行、审计日志、成本统计和 Skill 模板沉淀。
- 设计 Skill-first 成本优化策略，对高频指标查询采用确定性 SQL 模板和规则校验，减少无效 LLM 调用并记录 token/tool 成本。

### 简历描述版本 2

- 负责设计并实现企业级安全数据分析 Agent 系统，整合 FastAPI、LangGraph、LangChain、MySQL 与 React 控制台，形成从问答到结果展示的完整闭环。
- 构建 SQL Guard、审批流、审计日志和 MCP 工具访问层，确保自然语言生成 SQL 在只读、安全、可审计前提下执行。
- 通过 Skill 模板化和规则优先策略优化高频查询链路，降低 LLM 调用成本并提升查询稳定性。

## English Resume Version

### Project Title

SafeSQL-Agent: Secure Multi-Agent Platform for Enterprise Data Analytics

### Resume Bullets

- Built a secure data analytics platform using FastAPI, LangGraph, LangChain, MySQL, and a React dashboard to support natural-language-to-SQL workflows for business users.
- Designed a three-agent workflow including Query Planner, SQL Safety Executor, and Report & Skill Memory agents for planning, SQL safety control, approval routing, and report generation.
- Implemented a rule-based SQL Guard and RBAC model with three roles (`intern`, `business_analyst`, `data_admin`) to block dangerous SQL, protect sensitive fields, and control detailed-query access.
- Wrapped database execution and audit/skill operations with MCP-based tool services, while preserving local fallback for reliability and recording cost metrics such as LLM calls, tool calls, token estimates, and execution time.

## 面试时可强调的点

- 这个项目不是普通聊天机器人，而是“受控的数据分析 Agent”
- 安全设计是主线，不是附加功能
- MCP 和 fallback 兼顾了工程化封装与系统可用性
- Skill-first 是明显的成本优化思路，能体现工程判断
