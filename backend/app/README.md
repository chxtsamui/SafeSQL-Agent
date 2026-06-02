# app

`app/` 是后端主代码目录。

当前结构采用“业务模块 + 平台能力 + 兼容壳”三层思路，目的是在不破坏已有功能的前提下，让目录更适合长期维护。

## 目录分工

- `modules/`
  业务模块入口。新功能优先按业务能力落在这里。
- `api/`
  兼容层路由壳，保留旧的 `app.api.*` 导入路径。
- `schemas/`
  兼容层 Schema 壳，保留旧的 `app.schemas.*` 导入路径。
- `core/`
  配置、认证、用户上下文等核心基础能力。
- `db/`
  MySQL 访问与底层数据库辅助函数。
- `security/`
  SQL Guard、RBAC 规则等安全能力。
- `services/`
  审计、Skill、数据库服务等跨模块服务封装。
- `mcp_clients/`
  后端调用 MCP Server 的客户端封装。
- `graph/`
  LangGraph 工作流定义。
- `agents/`
  Query Planner、SQL Safety Executor、Report & Skill Memory 等智能体实现。
- `skills/`
  Safe Text-to-SQL、Business Report 等 Skill 实现。
- `cost/`
  成本统计相关能力。

## 当前推荐的开发约定

- 新增 API：优先放在 `modules/<domain>/api.py`
- 新增请求/响应模型：优先放在 `modules/<domain>/schemas.py`
- 公共平台能力：放在 `core / db / security / services / mcp_clients / graph`
- 保留 `api/` 与 `schemas/` 作为兼容层，不再继续扩散业务逻辑

## 为什么保留兼容层

项目已经经过多阶段演进，直接删除旧的 `app/api` 和 `app/schemas` 会让很多导入路径一次性失效。

因此当前策略是：

- `modules/` 作为新结构
- `api/` 与 `schemas/` 作为薄壳转发

这样既能逐步清理目录，又不会在当前阶段引入大面积回归风险。
