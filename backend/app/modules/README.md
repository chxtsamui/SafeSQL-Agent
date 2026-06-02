# app/modules

`app/modules/` 用于按业务能力组织后端模块，而不是继续把 API、Schema 和业务入口完全按技术层分散摆放。

## 当前已归档的模块

- `auth`
- `health`
- `query`
- `approval`
- `audit`
- `skills`
- `sql_check`

## 设计原则

- `api.py`
  当前模块的 FastAPI 路由入口
- `schemas.py`
  当前模块的请求与响应模型
- 模块内部优先表达“业务边界”，而不是表达“技术层次”

例如：

- 想看审批功能，就先进入 `modules/approval/`
- 想看查询入口，就先进入 `modules/query/`
- 想看审计接口，就先进入 `modules/audit/`

## 与公共能力的关系

`modules/` 只负责组织业务入口，并不重复实现底层公共能力。

公共能力仍然复用：

- `app/core`
- `app/db`
- `app/security`
- `app/services`
- `app/mcp_clients`
- `app/graph`
- `app/agents`
- `app/skills`

## 兼容说明

旧的 `app/api/*.py` 和 `app/schemas/*.py` 仍然保留为兼容壳，避免现有导入路径立刻失效。

后续如果继续清理目录，应当优先让新代码依赖 `modules/`，而不是继续向旧壳里增加业务逻辑。
