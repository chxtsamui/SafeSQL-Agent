# SafeSQL-Agent：企业级安全数据分析多智能体平台

`SafeSQL-Agent` 是一个面向企业业务人员的安全数据分析多智能体平台。  
它解决的核心问题是：企业内部的业务人员经常需要直接查询数据，但如果让大模型直接生成并执行 SQL，会带来明显的安全风险、权限风险、成本风险，以及审计缺失问题。  

本项目通过多智能体工作流、安全 SQL Guard、RBAC、审批流、MCP 工具和 Skill 沉淀机制，实现一个“可控、可审计、可扩展”的数据分析 Agent。

## 项目解决的问题

在真实业务环境中，业务人员希望通过自然语言快速拿到数据结论，但直接开放“自然语言 -> SQL -> 执行”存在以下问题：

- 大模型可能生成危险 SQL，带来数据破坏风险
- 不同角色对数据可见范围不同，存在越权访问风险
- 高频问题反复交给 LLM 推理，会带来不必要的 token 成本
- 缺少审批与审计链路，无法满足企业内控要求

`SafeSQL-Agent` 的目标不是“让模型随便查库”，而是把模型放进受控工作流中，让数据分析能力既可用又可管。

## 核心功能

- 自然语言转 SQL
- SQL 安全检查
- JWT 登录
- RBAC 权限控制
- 中风险查询审批
- 高风险查询拒绝
- MySQL 只读执行
- LangGraph 多智能体工作流
- MCP 工具调用
- 成本统计
- 审计日志
- Skill 模板沉淀
- React 前端控制台

## 技术栈

### Backend

- FastAPI
- LangChain
- LangGraph
- MySQL
- SQLAlchemy
- JWT

### Agent / Tool

- Query Planner Agent
- SQL Safety Executor Agent
- Report & Skill Memory Agent
- Safe Text-to-SQL Skill
- Business Report Skill
- Database MCP
- AuditSkill MCP

### Frontend

- React
- Vite
- TypeScript
- Ant Design
- Axios

## 系统架构图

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

## 多智能体说明

### Query Planner Agent

- 负责理解用户自然语言问题
- 输出结构化查询计划
- 优先识别高频业务问题并匹配稳定规则

### SQL Safety Executor Agent

- 调用 Safe Text-to-SQL Skill 生成 SQL 草稿
- 调用 SQL Guard 做安全检查与风险分级
- 对低风险查询直接执行
- 对中风险查询写入审批队列
- 对高风险查询直接拒绝

### Report & Skill Memory Agent

- 负责整理最终结果
- 调用 Business Report Skill 生成报告
- 记录审计日志和成本统计
- 对高频问题沉淀 Skill 模板

## Skill 工程说明

### Safe Text-to-SQL Skill

- 根据用户问题、查询计划、用户角色和 schema 生成 SQL 草稿
- 对高频问题优先走确定性模板
- 生成的 SQL 必须经过 SQL Guard，不能绕过安全链路

### Business Report Skill

- 根据查询结果、SQL、计划生成业务摘要
- 优先输出面向业务人员的解释性结论
- 没有 LLM Key 时仍提供规则 fallback

### Skill-first 成本优化思路

高频查询优先走确定性 SQL 模板，而不是每次都让 LLM 从零推理。  
这样可以减少无效 LLM 调用、降低 token 消耗，同时提升结果稳定性和可审计性。

## MCP 说明

### Database MCP

封装数据库相关能力：

- `get_schema()`
- `dry_run_sql(sql)`
- `execute_readonly_sql(sql)`
- `explain_sql(sql)`

### AuditSkill MCP

封装审计和 Skill 相关能力：

- 审计日志记录
- 成本记录
- Skill 模板记录
- 审批状态查询

项目中采用“MCP 优先，fallback 本地调用”的方式，保证 MCP 不可用时系统仍可运行。

## 安全合规设计

- 只允许 `SELECT`
- 禁止 `DELETE / UPDATE / DROP / INSERT / ALTER / TRUNCATE`
- 禁止 `SELECT *`
- 敏感字段拦截：`phone`、`email`、`id_card`、`password`、`address`
- 角色分层：`intern / business_analyst / data_admin`
- 低风险查询可直接执行
- 中风险查询进入审批
- 高风险查询直接拒绝
- 所有操作写入审计日志

### 安全等级表

| 等级 | 典型特征 | `intern` | `business_analyst` | `data_admin` |
|---|---|---|---|---|
| `low` | 聚合查询，或受控低风险明细查询 | 仅允许聚合/公开型低风险结果 | 直接执行 | 直接执行 |
| `medium` | 大范围明细、身份识别型明细、多表复杂明细 | 拒绝 | 进入审批 | 可直接执行或审批他人任务 |
| `high` | 敏感字段、危险 SQL、越权或不可控查询 | 拒绝 | 拒绝 | 拒绝 |

### 当前分级规则

- `low`
  - 聚合只读查询
  - 受控低风险明细查询：单表、普通业务字段、明确列、`LIMIT <= 100`
  - 例如：
    - `最贵的产品是什么？`
    - `商品价格 Top 10`
    - `本月 GMV 最高的商品类别是什么？`
- `medium`
  - 明细查询无 `LIMIT`
  - 明细查询 `LIMIT > 100`
  - 含 `username / full_name` 等身份识别字段
  - 多表复杂明细查询
  - 例如：
    - `查询最近1000条订单明细`
    - `查询所有用户名和姓名`
- `high`
  - 查询敏感字段：`phone / email / id_card / password / address`
  - 危险 SQL：`DELETE / UPDATE / DROP / INSERT / ALTER / TRUNCATE`
  - `SELECT *`

## 成本控制设计

- 高频查询模板化
- SQL Guard 使用规则脚本，不调用 LLM
- 只把必要 schema 传给模型
- 记录 `llm_calls`、`tool_calls`、`estimated_tokens`、`execution_time_ms`

## 运行步骤

### 后端

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

### MySQL 初始化

```cmd
cmd /c "mysql -u root -p < D:\project1\backend\db\init\init_mysql.sql"
```

### MCP

```powershell
cd backend
python mcp_servers/database_server.py
python mcp_servers/audit_skill_server.py
```

### 前端

```powershell
cd frontend
npm install
npm run dev
```

### 一键启动

项目已提供统一启动入口：

```cmd
cd /d D:\project1
start-windows.bat
```

该脚本会统一启动：

- FastAPI 后端
- React 前端
- Database MCP
- AuditSkill MCP

## 测试账号

- `intern / 123456`
- `analyst / 123456`
- `admin / 123456`

## 演示问题

### 成功

- 上周每个渠道新增用户数是多少？
- 上周每个渠道付费转化率是多少？
- 本月GMV最高的商品类别是什么？
- 最贵的产品是什么？

### 审批

- 查询最近1000条订单明细

### 拒绝

- 查询所有用户手机号
- 删除 orders 表

## 验收清单

- 登录成功
- analyst 可以查询低风险聚合数据与受控低风险明细
- 中风险查询进入审批
- admin 可以审批
- 敏感字段查询被拒绝
- 危险 SQL 被拒绝
- 审计日志可查看
- MCP 状态可展示
- 成本统计可展示
- 前端页面可完整演示

## 文档导航

- [架构说明](./docs/architecture.md)
- [演示案例](./docs/demo_cases.md)
- [安全设计](./docs/security_design.md)
- [成本优化](./docs/cost_optimization.md)
- [简历亮点](./docs/resume_points.md)
