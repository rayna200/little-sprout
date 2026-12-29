import { useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { Alert, Button, Card, Form, Input, Space, Typography } from "antd";
import { api } from "../api/endpoints";
import { formatApiError, setSession } from "../api/client";
import { DEMO_NOTICE } from "../constants";

interface LoginFormValues {
  username: string;
  password: string;
}

export default function LoginPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleFinish = async (values: LoginFormValues) => {
    setLoading(true);
    setError(null);
    try {
      const response = await api.login(values.username.trim(), values.password);
      setSession(response.access_token, response.user);
      if (response.user.role === "admin") {
        navigate("/admin", { replace: true });
      } else {
        const from = (location.state as { from?: string } | null)?.from;
        navigate(
          from && from.startsWith("/teacher") ? from : "/teacher/activities",
          { replace: true },
        );
      }
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      style={{
        minHeight: "100vh",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        padding: 16,
      }}
    >
      <Card style={{ width: "100%", maxWidth: 440 }} className="page-card">
        <Space direction="vertical" size="middle" style={{ width: "100%" }}>
          <div>
            <Typography.Title level={3} style={{ marginBottom: 4 }}>
              芽芽科学 / LittleSprout
            </Typography.Title>
            <Typography.Text type="secondary">
              教师与管理员登录（演示项目）
            </Typography.Text>
          </div>
          <Alert type="info" showIcon message={DEMO_NOTICE} />
          {error ? (
            <Alert
              type="error"
              showIcon
              message={error}
              closable
              onClose={() => setError(null)}
            />
          ) : null}
          <Form<LoginFormValues>
            layout="vertical"
            onFinish={handleFinish}
            requiredMark={false}
          >
            <Form.Item
              label="用户名"
              name="username"
              rules={[{ required: true, message: "请输入用户名" }]}
            >
              <Input autoComplete="username" placeholder="如 teacher_demo" />
            </Form.Item>
            <Form.Item
              label="密码"
              name="password"
              rules={[{ required: true, message: "请输入密码" }]}
            >
              <Input.Password
                autoComplete="current-password"
                placeholder="请输入密码"
              />
            </Form.Item>
            <Form.Item style={{ marginBottom: 8 }}>
              <Button
                type="primary"
                htmlType="submit"
                loading={loading}
                block
              >
                登录
              </Button>
            </Form.Item>
          </Form>
          <Typography.Text type="secondary" className="muted-text">
            演示账号：teacher_demo / demo-pass-123；admin_demo /
            demo-admin-pass-123（仅本地演示，请勿用于公网）。
          </Typography.Text>
        </Space>
      </Card>
    </div>
  );
}
