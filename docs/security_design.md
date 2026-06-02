# SafeSQL-Agent 安全设计

## 设计目标

本项目的核心原则不是“让模型拥有数据库权限”，而是“让模型处在受控的数据访问工作流中”。

安全设计覆盖以下层面：

- SQL Guard
- RBAC
- 审批流
- 审计日志
- MCP 边界控制

## SQL Guard

SQL Guard 采用规则优先策略，不依赖 LLM 做安全裁决。

当前规则包括：

- 只允许 `SELECT`
- 禁止 `DELETE`
- 禁止 `UPDATE`
- 禁止 `DROP`
- 禁止 `INSERT`
- 禁止 `ALTER`
- 禁止 `TRUNCATE`
- 禁止多语句执行
- 禁止 `SELECT *`

### 敏感字段拦截

以下字段被视为敏感字段：

- `phone`
- `email`
- `id_card`
- `password`
- `address`

命中后直接判为高风险并拒绝。

## RBAC

系统定义三类角色：

### intern

- 只能查询聚合数据
- 不能查询明细数据
- 不能通过审批绕过限制

### business_analyst

- 可以查询低风险聚合数据
- 可以发起中风险明细查询申请
- 不能访问敏感字段

### data_admin

- 可以查看全部审计信息
- 可以审批中风险查询
- 对部分中风险只读查询可直接执行

## 审批流

对于通过 SQL Guard、但被判定为 `medium` 的查询：

- 不直接执行
- 写入 `pending_approvals`
- 等待 `data_admin` 审批

审批通过后：

- 再次调用 SQL Guard
- 再次检查危险关键字
- 再次确认只允许 `SELECT`
- 优先通过 Database MCP 执行

审批拒绝后：

- 不执行 SQL
- 更新 `pending_approvals`
- 写审计日志

## 审计日志

所有关键链路都会记录审计日志，包括：

- 谁发起了查询
- 生成了什么 SQL
- 风险等级是什么
- 是否允许执行
- 是否需要审批
- 审批人是谁
- 是否被拒绝
- LLM 调用次数
- Tool 调用次数
- Token 预估
- 执行耗时

## MCP 不绕过安全检查

MCP 在项目中是工具访问层，而不是权限绕过层。

约束如下：

- SQL Guard 在 MCP 之前执行
- Database MCP 内部再次限制只读
- AuditSkill MCP 只负责记录，不参与权限放行
- MCP 不可用时 fallback 到本地服务，但仍保留同样的安全约束
