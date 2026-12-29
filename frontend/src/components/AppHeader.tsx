import type { ReactNode } from "react";
import { useNavigate } from "react-router-dom";
import { Button, Layout, Space, Tag, Typography } from "antd";
import { clearSession, getStoredUser } from "../api/client";

const { Header } = Layout;

interface AppHeaderProps {
  title: string;
  extra?: ReactNode;
}

export function AppHeader({ title, extra }: AppHeaderProps) {
  const navigate = useNavigate();
  const user = getStoredUser();

  return (
    <Header className="app-header">
      <Space size="middle" wrap>
        <Typography.Title level={4} style={{ margin: 0, color: "#fff" }}>
          芽芽科学 / LittleSprout
        </Typography.Title>
        <Typography.Text style={{ color: "rgba(255,255,255,0.85)" }}>
          {title}
        </Typography.Text>
      </Space>
      <Space size="small" wrap>
        {extra}
        {user ? (
          <Tag color="green">
            {user.display_name}（{user.role === "admin" ? "管理员" : "教师"}）
          </Tag>
        ) : null}
        <Button
          size="small"
          onClick={() => {
            clearSession();
            navigate("/login", { replace: true });
          }}
        >
          退出
        </Button>
      </Space>
    </Header>
  );
}
