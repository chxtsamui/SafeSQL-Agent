# Backend

`backend/` 是 `SafeSQL-Agent` 的后端工程目录，负责承载：

- FastAPI API
- JWT 登录与当前用户信息
- SQL Guard 与 RBAC
- LangGraph 多智能体工作流
- MCP Client 与 MCP Server
- MySQL 初始化与迁移脚本

## 目录说明

- `app/`
  后端应用源码。当前已经开始按“业务模块”组织 API，同时保留兼容层。
- `app/modules/`
  面向业务能力的模块入口，例如 `auth`、`query`、`approval`、`audit`、`skills`。
- `app/api/`
  兼容层路由壳，继续保留旧导入路径，避免已有代码一次性失效。
- `app/schemas/`
  兼容层 Schema 壳，继续保留旧导入路径。
- `db/init/`
  数据库初始化脚本。
- `db/migrations/`
  数据库迁移与修复脚本。
- `mcp_servers/`
  Database MCP 与 AuditSkill MCP 服务。
- `scripts/`
  后端内部开发辅助脚本。

## 当前推荐的后端分层

- 业务入口：
  `app/modules/*`
- 平台能力：
  `app/core`、`app/db`、`app/security`、`app/services`、`app/mcp_clients`、`app/graph`
- 智能体与 Skill：
  `app/agents`、`app/skills`

这样的结构比单纯按 `api / schemas / services` 平铺更容易定位问题：

- 查“审批功能”时，优先看 `app/modules/approval/`
- 查“查询功能”时，优先看 `app/modules/query/`
- 查“安全规则”时，看 `app/security/`
- 查“MCP 调用链路”时，看 `app/mcp_clients/` 与 `mcp_servers/`

## 本地运行

```powershell
cd D:\project1\backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

## 一键开发启动

如果你不想分别启动 backend、frontend 和两个 MCP 服务，可以直接使用：

```cmd
cd /d D:\project1
start-windows.bat
```

如果你只想从后端目录触发整套开发栈，也可以使用：

```cmd
cd /d D:\project1\backend
scripts\start_dev_stack.bat
```

## 初始化数据库

将 [init_mysql.sql](/D:/project1/backend/db/init/init_mysql.sql) 导入 MySQL：

```cmd
cmd /c "mysql -u root -p < D:\project1\backend\db\init\init_mysql.sql"
```

## 迁移脚本

如需处理旧表结构，可以参考：

- [migrate_stage2_audit_logs.sql](/D:/project1/backend/db/migrations/migrate_stage2_audit_logs.sql)
- [reset_audit_logs_stage2.sql](/D:/project1/backend/db/migrations/reset_audit_logs_stage2.sql)
