from app.db.mysql import execute_write, fetch_all, fetch_one, get_table_columns


def _ensure_audit_logs_schema() -> set[str]:
    columns = set(get_table_columns("audit_logs"))
    alterations = {
        "approval_comment": "ALTER TABLE audit_logs ADD COLUMN approval_comment TEXT NULL AFTER approved_by",
        "execution_result": "ALTER TABLE audit_logs ADD COLUMN execution_result LONGTEXT NULL AFTER reject_reason",
        "mcp_status_text": "ALTER TABLE audit_logs ADD COLUMN mcp_status_text TEXT NULL AFTER execution_result",
    }
    for column_name, statement in alterations.items():
        if column_name not in columns:
            execute_write(statement)
            columns.add(column_name)
    return columns


def _ensure_pending_approvals_schema() -> set[str]:
    columns = set(get_table_columns("pending_approvals"))
    alterations = {
        "task_id": "ALTER TABLE pending_approvals ADD COLUMN task_id VARCHAR(64) NULL AFTER id",
        "requester_role": "ALTER TABLE pending_approvals ADD COLUMN requester_role VARCHAR(64) NULL AFTER requester_username",
        "question": "ALTER TABLE pending_approvals ADD COLUMN question TEXT NULL AFTER approver_username",
        "generated_sql": "ALTER TABLE pending_approvals ADD COLUMN generated_sql TEXT NULL AFTER question",
        "risk_level": "ALTER TABLE pending_approvals ADD COLUMN risk_level VARCHAR(16) NULL AFTER generated_sql",
        "reason": "ALTER TABLE pending_approvals ADD COLUMN reason TEXT NULL AFTER risk_level",
        "approval_comment": "ALTER TABLE pending_approvals ADD COLUMN approval_comment TEXT NULL AFTER approval_status",
        "execution_result": "ALTER TABLE pending_approvals ADD COLUMN execution_result LONGTEXT NULL AFTER approval_comment",
    }
    for column_name, statement in alterations.items():
        if column_name not in columns:
            execute_write(statement)
            columns.add(column_name)
    return columns


def log_task(
    task_id: str,
    task_name: str,
    run_status: str,
    input_text: str | None,
    output_text: str | None,
) -> dict:
    execute_write(
        """
        INSERT INTO task_runs (
            task_name,
            run_status,
            input_text,
            output_text,
            cost_tokens,
            cost_amount
        ) VALUES (
            :task_name,
            :run_status,
            :input_text,
            :output_text,
            0,
            0
        )
        """,
        {
            "task_name": f"query:{task_id}:{task_name}",
            "run_status": run_status,
            "input_text": input_text,
            "output_text": output_text,
        },
    )
    return {"logged": True, "task_name": f"query:{task_id}:{task_name}"}


def log_sql(
    task_id: str,
    username: str,
    role: str,
    question: str | None,
    generated_sql: str,
    risk_level: str,
    allowed: bool,
    need_approval: bool,
    approved_by: str | None,
    approval_comment: str | None = None,
    reject_reason: str | None = None,
    execution_result: str | None = None,
    mcp_status_text: str | None = None,
    llm_calls: int = 0,
    tool_calls: int = 0,
    estimated_tokens: int = 0,
    execution_time_ms: int = 0,
) -> dict:
    _ensure_audit_logs_schema()
    existing = fetch_one(
        "SELECT id FROM audit_logs WHERE task_id = :task_id LIMIT 1",
        {"task_id": task_id},
    )

    payload = {
        "task_id": task_id,
        "username": username,
        "role": role,
        "question": question,
        "generated_sql": generated_sql,
        "risk_level": risk_level,
        "allowed": 1 if allowed else 0,
        "need_approval": 1 if need_approval else 0,
        "approved_by": approved_by,
        "approval_comment": approval_comment,
        "reject_reason": reject_reason,
        "execution_result": execution_result,
        "mcp_status_text": mcp_status_text,
        "llm_calls": llm_calls,
        "tool_calls": tool_calls,
        "estimated_tokens": estimated_tokens,
        "execution_time_ms": execution_time_ms,
    }

    if existing:
        execute_write(
            """
            UPDATE audit_logs
            SET username = :username,
                role = :role,
                question = :question,
                generated_sql = :generated_sql,
                risk_level = :risk_level,
                allowed = :allowed,
                need_approval = :need_approval,
                approved_by = :approved_by,
                approval_comment = :approval_comment,
                reject_reason = :reject_reason,
                execution_result = :execution_result,
                mcp_status_text = :mcp_status_text,
                llm_calls = :llm_calls,
                tool_calls = :tool_calls,
                estimated_tokens = :estimated_tokens,
                execution_time_ms = :execution_time_ms
            WHERE task_id = :task_id
            """,
            payload,
        )
    else:
        execute_write(
            """
            INSERT INTO audit_logs (
                task_id,
                username,
                role,
                question,
                generated_sql,
                risk_level,
                allowed,
                need_approval,
                approved_by,
                approval_comment,
                reject_reason,
                execution_result,
                mcp_status_text,
                llm_calls,
                tool_calls,
                estimated_tokens,
                execution_time_ms
            ) VALUES (
                :task_id,
                :username,
                :role,
                :question,
                :generated_sql,
                :risk_level,
                :allowed,
                :need_approval,
                :approved_by,
                :approval_comment,
                :reject_reason,
                :execution_result,
                :mcp_status_text,
                :llm_calls,
                :tool_calls,
                :estimated_tokens,
                :execution_time_ms
            )
            """,
            payload,
        )
    return {"logged": True, "task_id": task_id}


def log_cost(
    task_id: str,
    llm_calls: int,
    tool_calls: int,
    estimated_tokens: int,
    execution_time_ms: int,
) -> dict:
    _ensure_audit_logs_schema()
    execute_write(
        """
        UPDATE audit_logs
        SET llm_calls = :llm_calls,
            tool_calls = :tool_calls,
            estimated_tokens = :estimated_tokens,
            execution_time_ms = :execution_time_ms
        WHERE task_id = :task_id
        """,
        {
            "task_id": task_id,
            "llm_calls": llm_calls,
            "tool_calls": tool_calls,
            "estimated_tokens": estimated_tokens,
            "execution_time_ms": execution_time_ms,
        },
    )

    execute_write(
        """
        UPDATE task_runs
        SET cost_tokens = :cost_tokens
        WHERE task_name LIKE :task_name
        ORDER BY id DESC
        LIMIT 1
        """,
        {
            "cost_tokens": estimated_tokens,
            "task_name": f"query:{task_id}:%",
        },
    )
    return {"logged": True, "task_id": task_id}


def query_audit_logs(username: str, role: str) -> dict:
    _ensure_audit_logs_schema()
    base_query = """
        SELECT
            task_id,
            username,
            role,
            question,
            generated_sql,
            risk_level,
            allowed,
            need_approval,
            approved_by,
            reject_reason,
            llm_calls,
            tool_calls,
            estimated_tokens,
            execution_time_ms,
            created_at
        FROM audit_logs
    """
    params: dict = {}
    if role == "data_admin":
        query = base_query + " ORDER BY created_at DESC"
    else:
        query = base_query + " WHERE username = :username ORDER BY created_at DESC"
        params["username"] = username

    return {"items": fetch_all(query, params)}


def get_audit_log(task_id: str) -> dict | None:
    _ensure_audit_logs_schema()
    return fetch_one(
        """
        SELECT
            task_id,
            username,
            role,
            question,
            generated_sql,
            risk_level,
            allowed,
            need_approval,
            approved_by,
            approval_comment,
            reject_reason,
            execution_result,
            mcp_status_text,
            llm_calls,
            tool_calls,
            estimated_tokens,
            execution_time_ms,
            created_at
        FROM audit_logs
        WHERE task_id = :task_id
        LIMIT 1
        """,
        {"task_id": task_id},
    )


def create_pending_approval(
    task_id: str,
    request_no: str,
    requester_username: str,
    requester_role: str,
    approver_username: str | None,
    question: str | None,
    generated_sql: str,
    risk_level: str,
    reason: str,
    approval_status: str = "pending",
) -> dict:
    _ensure_pending_approvals_schema()
    existing = fetch_one(
        "SELECT id FROM pending_approvals WHERE task_id = :task_id LIMIT 1",
        {"task_id": task_id},
    )
    payload = {
        "task_id": task_id,
        "request_no": request_no,
        "requester_username": requester_username,
        "requester_role": requester_role,
        "approver_username": approver_username,
        "question": question,
        "generated_sql": generated_sql,
        "risk_level": risk_level,
        "reason": reason,
        "approval_status": approval_status,
        "approval_comment": None,
        "execution_result": None,
        "sql_text": generated_sql,
    }
    if existing:
        execute_write(
            """
            UPDATE pending_approvals
            SET requester_username = :requester_username,
                requester_role = :requester_role,
                approver_username = :approver_username,
                question = :question,
                generated_sql = :generated_sql,
                risk_level = :risk_level,
                reason = :reason,
                approval_status = :approval_status,
                approval_comment = :approval_comment,
                execution_result = :execution_result,
                sql_text = :sql_text
            WHERE task_id = :task_id
            """,
            payload,
        )
    else:
        execute_write(
            """
            INSERT INTO pending_approvals (
                task_id,
                request_no,
                requester_username,
                requester_role,
                approver_username,
                question,
                generated_sql,
                risk_level,
                reason,
                approval_status,
                approval_comment,
                execution_result,
                sql_text
            ) VALUES (
                :task_id,
                :request_no,
                :requester_username,
                :requester_role,
                :approver_username,
                :question,
                :generated_sql,
                :risk_level,
                :reason,
                :approval_status,
                :approval_comment,
                :execution_result,
                :sql_text
            )
            """,
            payload,
        )
    return {"saved": True, "task_id": task_id, "request_no": request_no}


def query_pending_approvals(status: str | None = "pending", task_id: str | None = None) -> dict:
    _ensure_pending_approvals_schema()
    query = """
        SELECT
            task_id,
            requester_username AS username,
            requester_role AS role,
            question,
            COALESCE(generated_sql, sql_text) AS generated_sql,
            risk_level,
            reason,
            approval_status AS status,
            approval_comment,
            approver_username AS approved_by,
            execution_result,
            created_at,
            updated_at
        FROM pending_approvals
        WHERE 1 = 1
    """
    params: dict = {}
    if status is not None:
        query += " AND approval_status = :status"
        params["status"] = status
    if task_id is not None:
        query += " AND task_id = :task_id"
        params["task_id"] = task_id
    query += " ORDER BY created_at DESC"
    return {"items": fetch_all(query, params)}


def get_pending_approval(task_id: str) -> dict | None:
    rows = query_pending_approvals(status=None, task_id=task_id)["items"]
    return rows[0] if rows else None


def update_pending_approval(
    task_id: str,
    approval_status: str,
    approver_username: str,
    approval_comment: str | None = None,
    execution_result: str | None = None,
) -> dict:
    _ensure_pending_approvals_schema()
    execute_write(
        """
        UPDATE pending_approvals
        SET approver_username = :approver_username,
            approval_status = :approval_status,
            approval_comment = :approval_comment,
            execution_result = :execution_result
        WHERE task_id = :task_id
        """,
        {
            "task_id": task_id,
            "approver_username": approver_username,
            "approval_status": approval_status,
            "approval_comment": approval_comment,
            "execution_result": execution_result,
        },
    )
    return {"updated": True, "task_id": task_id, "status": approval_status}


def save_skill_template(
    skill_name: str,
    skill_description: str,
    sql_template: str,
    risk_level: str,
    usage_increment: int = 1,
) -> dict:
    columns = set(get_table_columns("skill_templates"))
    select_fields = ["id"]
    if "usage_count" in columns:
        select_fields.append("usage_count")

    existing = fetch_one(
        f"SELECT {', '.join(select_fields)} FROM skill_templates WHERE skill_name = :skill_name LIMIT 1",
        {"skill_name": skill_name},
    )

    if existing and {"sql_template", "risk_level", "usage_count"}.issubset(columns):
        execute_write(
            """
            UPDATE skill_templates
            SET skill_description = :skill_description,
                sql_template = :sql_template,
                risk_level = :risk_level,
                usage_count = :usage_count,
                is_active = 1
            WHERE id = :id
            """,
            {
                "id": existing["id"],
                "skill_description": skill_description,
                "sql_template": sql_template,
                "risk_level": risk_level,
                "usage_count": int(existing.get("usage_count", 0)) + usage_increment,
            },
        )
        return {"saved": True, "skill_name": skill_name}

    if existing:
        execute_write(
            """
            UPDATE skill_templates
            SET skill_description = :skill_description,
                template_text = :template_text,
                is_active = 1
            WHERE id = :id
            """,
            {
                "id": existing["id"],
                "skill_description": skill_description,
                "template_text": sql_template,
            },
        )
        return {"saved": True, "skill_name": skill_name}

    if {"sql_template", "risk_level", "usage_count"}.issubset(columns):
        execute_write(
            """
            INSERT INTO skill_templates (
                skill_name,
                skill_description,
                sql_template,
                risk_level,
                usage_count,
                is_active
            ) VALUES (
                :skill_name,
                :skill_description,
                :sql_template,
                :risk_level,
                :usage_count,
                1
            )
            """,
            {
                "skill_name": skill_name,
                "skill_description": skill_description,
                "sql_template": sql_template,
                "risk_level": risk_level,
                "usage_count": usage_increment,
            },
        )
    else:
        execute_write(
            """
            INSERT INTO skill_templates (
                skill_name,
                skill_description,
                template_text,
                is_active
            ) VALUES (
                :skill_name,
                :skill_description,
                :template_text,
                1
            )
            """,
            {
                "skill_name": skill_name,
                "skill_description": skill_description,
                "template_text": sql_template,
            },
        )
    return {"saved": True, "skill_name": skill_name}


def list_skills() -> dict:
    columns = set(get_table_columns("skill_templates"))
    if "sql_template" in columns:
        rows = fetch_all(
            """
            SELECT skill_name, skill_description, sql_template, risk_level, usage_count, is_active, created_at
            FROM skill_templates
            ORDER BY created_at DESC
            """
        )
    else:
        rows = fetch_all(
            """
            SELECT skill_name, skill_description, template_text, is_active, created_at
            FROM skill_templates
            ORDER BY created_at DESC
            """
        )
    return {"items": rows}
