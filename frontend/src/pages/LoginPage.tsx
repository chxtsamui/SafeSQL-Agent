import { LockOutlined, UserOutlined } from "@ant-design/icons";
import { Alert, Button, Card, Form, Input, Space, Typography } from "antd";
import { useNavigate } from "react-router-dom";

import { login, saveAuthSession } from "../api/auth";
import type { LoginPayload } from "../types";

export default function LoginPage() {
  const navigate = useNavigate();

  const handleFinish = async (values: LoginPayload) => {
    const response = await login(values);
    saveAuthSession(response);
    navigate("/query", { replace: true });
  };

  return (
    <div
      style={{
        minHeight: "100vh",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        padding: 24,
      }}
    >
      <Card style={{ width: 420 }}>
        <Space direction="vertical" size={20} style={{ width: "100%" }}>
          <div>
            <Typography.Title level={3} style={{ marginBottom: 8 }}>
              SafeSQL-Agent
            </Typography.Title>
            <Typography.Text type="secondary">登录企业安全数据分析控制台</Typography.Text>
          </div>

          <Alert
            type="info"
            showIcon
            message="测试账号"
            description={
              <div>
                <div>intern / 123456</div>
                <div>analyst / 123456</div>
                <div>admin / 123456</div>
              </div>
            }
          />

          <Form layout="vertical" onFinish={handleFinish} initialValues={{ username: "analyst", password: "123456" }}>
            <Form.Item name="username" label="用户名" rules={[{ required: true, message: "请输入用户名" }]}>
              <Input prefix={<UserOutlined />} placeholder="请输入用户名" />
            </Form.Item>
            <Form.Item name="password" label="密码" rules={[{ required: true, message: "请输入密码" }]}>
              <Input.Password prefix={<LockOutlined />} placeholder="请输入密码" />
            </Form.Item>
            <Form.Item style={{ marginBottom: 0 }}>
              <Button type="primary" htmlType="submit" block>
                登录
              </Button>
            </Form.Item>
          </Form>
        </Space>
      </Card>
    </div>
  );
}
