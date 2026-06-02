USE safesql_agent;

DROP TABLE IF EXISTS audit_logs;

CREATE TABLE audit_logs (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  task_id VARCHAR(64) NOT NULL UNIQUE,
  username VARCHAR(64) NOT NULL,
  role VARCHAR(64) NOT NULL,
  question TEXT NULL,
  generated_sql TEXT NOT NULL,
  risk_level VARCHAR(16) NOT NULL,
  allowed TINYINT(1) NOT NULL DEFAULT 0,
  need_approval TINYINT(1) NOT NULL DEFAULT 0,
  approved_by VARCHAR(64) NULL,
  reject_reason TEXT NULL,
  llm_calls INT NOT NULL DEFAULT 0,
  tool_calls INT NOT NULL DEFAULT 0,
  estimated_tokens INT NOT NULL DEFAULT 0,
  execution_time_ms INT NOT NULL DEFAULT 0,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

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
  reject_reason,
  llm_calls,
  tool_calls,
  estimated_tokens,
  execution_time_ms
) VALUES
  (
    'task_seed_0001',
    'admin',
    'data_admin',
    'Review yesterday paid orders by channel',
    'SELECT channel_id, COUNT(*) AS paid_orders FROM orders GROUP BY channel_id',
    'low',
    1,
    0,
    'admin',
    NULL,
    0,
    1,
    0,
    12
  ),
  (
    'task_seed_0002',
    'analyst',
    'business_analyst',
    'Show paid users with contact details',
    'SELECT username, phone FROM users LIMIT 100',
    'high',
    0,
    0,
    NULL,
    'Sensitive fields are not allowed: phone',
    0,
    1,
    0,
    9
  );
