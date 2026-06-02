import {
  AuditOutlined,
  FileSearchOutlined,
  LogoutOutlined,
  RobotOutlined,
  SafetyCertificateOutlined,
} from "@ant-design/icons";
import { Avatar, Button, Layout, Menu, Space, Tag, Typography } from "antd";
import type { MenuProps } from "antd";
import { Outlet, useLocation, useNavigate } from "react-router-dom";

import { clearAuthStorage, getStoredUser } from "../api/auth";
import { formatRoleLabel } from "../utils/labels";

const { Header, Sider, Content } = Layout;

const menuItems: MenuProps["items"] = [
  { key: "/query", icon: <RobotOutlined />, label: "数据分析" },
  { key: "/approvals", icon: <SafetyCertificateOutlined />, label: "审批中心" },
  { key: "/audit", icon: <AuditOutlined />, label: "审计日志" },
  { key: "/skills", icon: <FileSearchOutlined />, label: "Skill 库" },
];

export default function AppLayout() {
  const navigate = useNavigate();
  const location = useLocation();
  const user = getStoredUser();

  const handleLogout = () => {
    clearAuthStorage();
    navigate("/login", { replace: true });
  };

  return (
    <Layout style={{ minHeight: "100vh" }}>
      <Sider width={240} theme="light">
        <div style={{ padding: 20, borderBottom: "1px solid #f0f0f0" }}>
          <Typography.Title level={4} style={{ margin: 0 }}>
            SafeSQL-Agent
          </Typography.Title>
          <Typography.Text type="secondary">安全数据分析控制台</Typography.Text>
        </div>
        <Menu
          mode="inline"
          selectedKeys={[location.pathname]}
          items={menuItems}
          onClick={({ key }) => navigate(key)}
          style={{ borderInlineEnd: "none", paddingTop: 12 }}
        />
      </Sider>
      <Layout>
        <Header
          style={{
            background: "#fff",
            paddingInline: 24,
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            borderBottom: "1px solid #f0f0f0",
          }}
        >
          <div>
            <Typography.Title level={5} style={{ margin: 0 }}>
              企业数据分析工作台
            </Typography.Title>
            <Typography.Text type="secondary">
              聚焦 SQL 安全、审批、审计与 Skill 沉淀
            </Typography.Text>
          </div>
          <Space>
            <Avatar>{user?.username?.slice(0, 1).toUpperCase() || "U"}</Avatar>
            <div style={{ textAlign: "right" }}>
              <Typography.Text strong>{user?.username || "-"}</Typography.Text>
              <br />
              <Tag color="blue">{formatRoleLabel(user?.role)}</Tag>
            </div>
            <Button icon={<LogoutOutlined />} onClick={handleLogout}>
              退出登录
            </Button>
          </Space>
        </Header>
        <Content style={{ padding: 24 }}>
          <Outlet />
        </Content>
      </Layout>
    </Layout>
  );
}
