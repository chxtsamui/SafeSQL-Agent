USE safesql_agent;

ALTER TABLE audit_logs
  ADD COLUMN task_id VARCHAR(64) NULL,
  ADD COLUMN username VARCHAR(64) NULL,
  ADD COLUMN role VARCHAR(64) NULL,
  ADD COLUMN question TEXT NULL,
  ADD COLUMN generated_sql TEXT NULL,
  ADD COLUMN risk_level VARCHAR(16) NULL,
  ADD COLUMN allowed TINYINT(1) NOT NULL DEFAULT 0,
  ADD COLUMN need_approval TINYINT(1) NOT NULL DEFAULT 0,
  ADD COLUMN approved_by VARCHAR(64) NULL,
  ADD COLUMN reject_reason TEXT NULL,
  ADD COLUMN llm_calls INT NOT NULL DEFAULT 0,
  ADD COLUMN tool_calls INT NOT NULL DEFAULT 0,
  ADD COLUMN estimated_tokens INT NOT NULL DEFAULT 0,
  ADD COLUMN execution_time_ms INT NOT NULL DEFAULT 0;

UPDATE audit_logs
SET
  task_id = COALESCE(task_id, CONCAT('legacy_task_', id)),
  username = COALESCE(username, actor_username),
  role = COALESCE(role, CASE actor_username
    WHEN 'admin' THEN 'data_admin'
    WHEN 'analyst' THEN 'business_analyst'
    WHEN 'intern' THEN 'intern'
    ELSE 'unknown'
  END),
  question = COALESCE(question, detail_text),
  generated_sql = COALESCE(generated_sql, target_resource),
  risk_level = COALESCE(risk_level, CASE action_status
    WHEN 'success' THEN 'low'
    WHEN 'pending' THEN 'medium'
    ELSE 'high'
  END),
  allowed = COALESCE(allowed, CASE action_status
    WHEN 'success' THEN 1
    ELSE 0
  END),
  need_approval = COALESCE(need_approval, CASE action_status
    WHEN 'pending' THEN 1
    ELSE 0
  END),
  approved_by = COALESCE(approved_by, CASE
    WHEN action_status = 'success' AND actor_username = 'admin' THEN 'admin'
    ELSE NULL
  END),
  reject_reason = COALESCE(reject_reason, CASE
    WHEN action_status = 'failed' THEN detail_text
    ELSE NULL
  END),
  llm_calls = COALESCE(llm_calls, 0),
  tool_calls = COALESCE(tool_calls, 1),
  estimated_tokens = COALESCE(estimated_tokens, 0),
  execution_time_ms = COALESCE(execution_time_ms, 0)
WHERE task_id IS NULL
   OR username IS NULL
   OR role IS NULL
   OR generated_sql IS NULL
   OR risk_level IS NULL;

ALTER TABLE audit_logs
  MODIFY COLUMN task_id VARCHAR(64) NOT NULL,
  MODIFY COLUMN username VARCHAR(64) NOT NULL,
  MODIFY COLUMN role VARCHAR(64) NOT NULL,
  MODIFY COLUMN generated_sql TEXT NOT NULL,
  MODIFY COLUMN risk_level VARCHAR(16) NOT NULL;

ALTER TABLE audit_logs
  ADD UNIQUE KEY uq_audit_logs_task_id (task_id);
