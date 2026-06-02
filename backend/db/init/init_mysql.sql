CREATE DATABASE IF NOT EXISTS safesql_agent
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_unicode_ci;

USE safesql_agent;

DROP TABLE IF EXISTS task_runs;
DROP TABLE IF EXISTS skill_templates;
DROP TABLE IF EXISTS pending_approvals;
DROP TABLE IF EXISTS audit_logs;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS users;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS channels;

CREATE TABLE channels (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  channel_name VARCHAR(64) NOT NULL,
  channel_code VARCHAR(64) NOT NULL UNIQUE,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE users (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  username VARCHAR(64) NOT NULL UNIQUE,
  full_name VARCHAR(128) NOT NULL,
  channel_id BIGINT NOT NULL,
  is_paid TINYINT(1) NOT NULL DEFAULT 0,
  created_at DATETIME NOT NULL,
  FOREIGN KEY (channel_id) REFERENCES channels(id)
);

CREATE TABLE products (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  product_name VARCHAR(128) NOT NULL,
  category_name VARCHAR(64) NOT NULL,
  price DECIMAL(12, 2) NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE orders (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  order_no VARCHAR(64) NOT NULL UNIQUE,
  user_id BIGINT NOT NULL,
  product_id BIGINT NOT NULL,
  channel_id BIGINT NOT NULL,
  quantity INT NOT NULL DEFAULT 1,
  amount DECIMAL(12, 2) NOT NULL,
  order_status VARCHAR(32) NOT NULL DEFAULT 'paid',
  paid_at DATETIME NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (user_id) REFERENCES users(id),
  FOREIGN KEY (product_id) REFERENCES products(id),
  FOREIGN KEY (channel_id) REFERENCES channels(id)
);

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
  approval_comment TEXT NULL,
  reject_reason TEXT NULL,
  execution_result LONGTEXT NULL,
  mcp_status_text TEXT NULL,
  llm_calls INT NOT NULL DEFAULT 0,
  tool_calls INT NOT NULL DEFAULT 0,
  estimated_tokens INT NOT NULL DEFAULT 0,
  execution_time_ms INT NOT NULL DEFAULT 0,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE pending_approvals (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  task_id VARCHAR(64) NULL,
  request_no VARCHAR(64) NOT NULL UNIQUE,
  requester_username VARCHAR(64) NOT NULL,
  requester_role VARCHAR(64) NULL,
  approver_username VARCHAR(64) NULL,
  question TEXT NULL,
  generated_sql TEXT NULL,
  risk_level VARCHAR(16) NULL,
  reason TEXT NULL,
  approval_status VARCHAR(32) NOT NULL DEFAULT 'pending',
  approval_comment TEXT NULL,
  execution_result LONGTEXT NULL,
  sql_text TEXT NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

CREATE TABLE skill_templates (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  skill_name VARCHAR(128) NOT NULL,
  skill_description TEXT NOT NULL,
  sql_template TEXT NOT NULL,
  risk_level VARCHAR(16) NOT NULL DEFAULT 'low',
  usage_count INT NOT NULL DEFAULT 0,
  is_active TINYINT(1) NOT NULL DEFAULT 1,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE task_runs (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  task_name VARCHAR(128) NOT NULL,
  run_status VARCHAR(32) NOT NULL,
  input_text TEXT NULL,
  output_text TEXT NULL,
  cost_tokens INT NOT NULL DEFAULT 0,
  cost_amount DECIMAL(12, 4) NOT NULL DEFAULT 0,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO channels (channel_name, channel_code) VALUES
  ('Website', 'web'),
  ('WeChat', 'wechat'),
  ('Douyin', 'douyin'),
  ('Offline Store', 'offline');

INSERT INTO products (product_name, category_name, price) VALUES
  ('Enterprise Dashboard', 'SaaS Subscription', 999.00),
  ('Marketing Analytics Suite', 'SaaS Subscription', 1499.00),
  ('Growth Bootcamp', 'Training Service', 2999.00),
  ('Private Traffic Consulting', 'Consulting Service', 4999.00),
  ('BI Practical Course', 'Training Service', 899.00),
  ('Channel Diagnostic Service', 'Consulting Service', 6999.00);

INSERT INTO users (username, full_name, channel_id, is_paid, created_at) VALUES
  ('web_u_01', 'Web User 01', 1, 1, DATE_SUB(CURDATE(), INTERVAL (WEEKDAY(CURDATE()) + 3) DAY) + INTERVAL 10 HOUR),
  ('web_u_02', 'Web User 02', 1, 0, DATE_SUB(CURDATE(), INTERVAL (WEEKDAY(CURDATE()) + 4) DAY) + INTERVAL 14 HOUR),
  ('web_u_03', 'Web User 03', 1, 1, DATE_SUB(CURDATE(), INTERVAL (WEEKDAY(CURDATE()) + 6) DAY) + INTERVAL 9 HOUR),
  ('wechat_u_01', 'Wechat User 01', 2, 1, DATE_SUB(CURDATE(), INTERVAL (WEEKDAY(CURDATE()) + 2) DAY) + INTERVAL 11 HOUR),
  ('wechat_u_02', 'Wechat User 02', 2, 1, DATE_SUB(CURDATE(), INTERVAL (WEEKDAY(CURDATE()) + 5) DAY) + INTERVAL 16 HOUR),
  ('wechat_u_03', 'Wechat User 03', 2, 0, DATE_SUB(CURDATE(), INTERVAL (WEEKDAY(CURDATE()) + 1) DAY) + INTERVAL 13 HOUR),
  ('douyin_u_01', 'Douyin User 01', 3, 1, DATE_SUB(CURDATE(), INTERVAL (WEEKDAY(CURDATE()) + 2) DAY) + INTERVAL 15 HOUR),
  ('douyin_u_02', 'Douyin User 02', 3, 0, DATE_SUB(CURDATE(), INTERVAL (WEEKDAY(CURDATE()) + 4) DAY) + INTERVAL 12 HOUR),
  ('douyin_u_03', 'Douyin User 03', 3, 1, DATE_SUB(CURDATE(), INTERVAL (WEEKDAY(CURDATE()) + 7) DAY) + INTERVAL 18 HOUR),
  ('offline_u_01', 'Offline User 01', 4, 1, DATE_SUB(CURDATE(), INTERVAL (WEEKDAY(CURDATE()) + 3) DAY) + INTERVAL 17 HOUR),
  ('offline_u_02', 'Offline User 02', 4, 0, DATE_SUB(CURDATE(), INTERVAL (WEEKDAY(CURDATE()) + 5) DAY) + INTERVAL 10 HOUR),
  ('offline_u_03', 'Offline User 03', 4, 1, DATE_SUB(CURDATE(), INTERVAL 10 DAY) + INTERVAL 9 HOUR);

INSERT INTO orders (order_no, user_id, product_id, channel_id, quantity, amount, order_status, paid_at) VALUES
  ('ORD-1001', 1, 1, 1, 1, 999.00, 'paid', DATE_SUB(CURDATE(), INTERVAL (WEEKDAY(CURDATE()) + 3) DAY) + INTERVAL 12 HOUR),
  ('ORD-1002', 3, 2, 1, 1, 1499.00, 'paid', DATE_SUB(CURDATE(), INTERVAL (WEEKDAY(CURDATE()) + 6) DAY) + INTERVAL 13 HOUR),
  ('ORD-1003', 4, 3, 2, 1, 2999.00, 'paid', DATE_SUB(CURDATE(), INTERVAL (WEEKDAY(CURDATE()) + 2) DAY) + INTERVAL 15 HOUR),
  ('ORD-1004', 5, 4, 2, 1, 4999.00, 'paid', DATE_SUB(CURDATE(), INTERVAL (WEEKDAY(CURDATE()) + 5) DAY) + INTERVAL 18 HOUR),
  ('ORD-1005', 7, 6, 3, 1, 6999.00, 'paid', DATE_SUB(CURDATE(), INTERVAL (WEEKDAY(CURDATE()) + 2) DAY) + INTERVAL 16 HOUR),
  ('ORD-1006', 9, 5, 3, 2, 1798.00, 'paid', DATE_SUB(CURDATE(), INTERVAL (WEEKDAY(CURDATE()) + 7) DAY) + INTERVAL 19 HOUR),
  ('ORD-1007', 10, 3, 4, 1, 2999.00, 'paid', DATE_SUB(CURDATE(), INTERVAL (WEEKDAY(CURDATE()) + 3) DAY) + INTERVAL 20 HOUR),
  ('ORD-1008', 12, 4, 4, 1, 4999.00, 'paid', DATE_SUB(CURDATE(), INTERVAL 8 DAY) + INTERVAL 14 HOUR),
  ('ORD-2001', 1, 4, 1, 1, 4999.00, 'paid', DATE_SUB(CURDATE(), INTERVAL DAYOFMONTH(CURDATE()) - 1 DAY) + INTERVAL 11 HOUR),
  ('ORD-2002', 4, 3, 2, 1, 2999.00, 'paid', DATE_SUB(CURDATE(), INTERVAL DAYOFMONTH(CURDATE()) - 3 DAY) + INTERVAL 15 HOUR),
  ('ORD-2003', 7, 6, 3, 1, 6999.00, 'paid', DATE_SUB(CURDATE(), INTERVAL DAYOFMONTH(CURDATE()) - 5 DAY) + INTERVAL 10 HOUR),
  ('ORD-2004', 10, 6, 4, 1, 6999.00, 'paid', DATE_SUB(CURDATE(), INTERVAL DAYOFMONTH(CURDATE()) - 7 DAY) + INTERVAL 16 HOUR),
  ('ORD-2005', 5, 2, 2, 1, 1499.00, 'paid', DATE_SUB(CURDATE(), INTERVAL DAYOFMONTH(CURDATE()) - 2 DAY) + INTERVAL 9 HOUR),
  ('ORD-2006', 3, 5, 1, 3, 2697.00, 'paid', DATE_SUB(CURDATE(), INTERVAL DAYOFMONTH(CURDATE()) - 4 DAY) + INTERVAL 13 HOUR);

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
    NULL,
    NULL,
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
    NULL,
    'Sensitive fields are not allowed: phone',
    NULL,
    NULL,
    0,
    1,
    0,
    9
  );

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
) VALUES
  (
    'task_seed_pending_0001',
    'APR-0001',
    'analyst',
    'business_analyst',
    'admin',
    'Show channel-level new users',
    'SELECT channel_name, COUNT(*) FROM users GROUP BY channel_name',
    'medium',
    'Detail or scoped read-only query requires admin approval.',
    'pending',
    NULL,
    NULL,
    'SELECT channel_name, COUNT(*) FROM users GROUP BY channel_name'
  );

INSERT INTO skill_templates (skill_name, skill_description, sql_template, risk_level, usage_count, is_active) VALUES
  (
    'weekly_channel_growth',
    'Weekly new users by channel template',
    'SELECT c.channel_name, COUNT(u.id) AS new_users FROM users u JOIN channels c ON u.channel_id = c.id WHERE YEARWEEK(u.created_at, 1) = YEARWEEK(CURDATE(), 1) - 1 GROUP BY c.channel_name ORDER BY new_users DESC',
    'low',
    3,
    1
  ),
  (
    'weekly_paid_conversion',
    'Weekly paid conversion by channel template',
    'SELECT c.channel_name, COUNT(u.id) AS new_users, SUM(CASE WHEN u.is_paid = 1 THEN 1 ELSE 0 END) AS paid_users, ROUND(SUM(CASE WHEN u.is_paid = 1 THEN 1 ELSE 0 END) / NULLIF(COUNT(u.id), 0), 4) AS conversion_rate FROM users u JOIN channels c ON u.channel_id = c.id WHERE YEARWEEK(u.created_at, 1) = YEARWEEK(CURDATE(), 1) - 1 GROUP BY c.channel_name ORDER BY conversion_rate DESC',
    'low',
    5,
    1
  ),
  (
    'monthly_top_gmv_category',
    'Monthly top GMV category template',
    'SELECT p.category_name, SUM(o.amount) AS gmv FROM orders o JOIN products p ON o.product_id = p.id WHERE YEAR(o.paid_at) = YEAR(CURDATE()) AND MONTH(o.paid_at) = MONTH(CURDATE()) GROUP BY p.category_name ORDER BY gmv DESC LIMIT 1',
    'low',
    4,
    1
  );

INSERT INTO task_runs (task_name, run_status, input_text, output_text, cost_tokens, cost_amount) VALUES
  ('seed_report_generation', 'success', 'mock input', 'mock output', 1200, 0.3200);
