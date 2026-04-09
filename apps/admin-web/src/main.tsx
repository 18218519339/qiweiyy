import React, { useEffect, useState } from "react";
import ReactDOM from "react-dom/client";
import { App, Spin } from "antd";
import type { AdminUser } from "./types";
import { fetchCurrentAdmin, loginAdmin, logoutAdmin, setUnauthorizedHandler, UnauthorizedError } from "./lib/api";
import Dashboard from "./pages/Dashboard";
import Login from "./pages/Login";

function Root() {
  const [currentUser, setCurrentUser] = useState<AdminUser | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setUnauthorizedHandler(() => {
      setCurrentUser(null);
      setError(null);
      setIsLoading(false);
    });
    return () => setUnauthorizedHandler(null);
  }, []);

  useEffect(() => {
    let active = true;

    async function loadCurrentUser() {
      try {
        const user = await fetchCurrentAdmin();
        if (active) {
          setCurrentUser(user);
          setError(null);
        }
      } catch (error) {
        if (active && !(error instanceof UnauthorizedError)) {
          setError("加载登录状态失败，请稍后重试。");
        }
      } finally {
        if (active) {
          setIsLoading(false);
        }
      }
    }

    void loadCurrentUser();
    return () => {
      active = false;
    };
  }, []);

  async function handleLogin(values: { username: string; password: string }) {
    setIsSubmitting(true);
    setError(null);
    try {
      const user = await loginAdmin(values.username, values.password);
      setCurrentUser(user);
    } catch (error) {
      if (error instanceof UnauthorizedError) {
        setError("账号或密码错误。");
        return;
      }
      setError("登录失败，请稍后重试。");
    } finally {
      setIsSubmitting(false);
    }
  }

  async function handleLogout() {
    try {
      await logoutAdmin();
    } finally {
      setCurrentUser(null);
      setError(null);
    }
  }

  if (isLoading) {
    return (
      <div style={{ minHeight: "100vh", display: "grid", placeItems: "center" }}>
        <Spin size="large" tip="正在检查登录状态..." />
      </div>
    );
  }

  if (!currentUser) {
    return <Login error={error} loading={isSubmitting} onLogin={handleLogin} />;
  }

  return <Dashboard currentUser={currentUser} onLogout={handleLogout} />;
}

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <App>
      <Root />
    </App>
  </React.StrictMode>,
);
