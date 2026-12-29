import type { ReactNode } from "react";
import { Navigate, useLocation } from "react-router-dom";
import { Button, Result } from "antd";
import { clearSession, getStoredUser, getToken } from "../api/client";
import type { Role } from "../api/types";

interface RequireAuthProps {
  role: Role;
  children: ReactNode;
}

export function RequireAuth({ role, children }: RequireAuthProps) {
  const location = useLocation();
  const token = getToken();
  const user = getStoredUser();

  if (!token || !user) {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  }

  if (user.role !== role) {
    return (
      <Result
        status="403"
        title="无权限访问"
        subTitle={
          role === "admin" ? "该页面仅管理员可访问。" : "该页面仅教师可访问。"
        }
        extra={
          <Button
            type="primary"
            onClick={() => {
              clearSession();
              window.location.assign("/login");
            }}
          >
            重新登录
          </Button>
        }
      />
    );
  }

  return <>{children}</>;
}
