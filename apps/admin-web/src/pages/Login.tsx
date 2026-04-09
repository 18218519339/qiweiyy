import { Alert, Button, Card, Form, Input, Space, Typography } from "antd";

type Props = {
  error: string | null;
  loading: boolean;
  onLogin: (values: { username: string; password: string }) => Promise<void>;
};

export default function Login({ error, loading, onLogin }: Props) {
  return (
    <div
      style={{
        minHeight: "100vh",
        display: "grid",
        placeItems: "center",
        padding: 16,
        background:
          "radial-gradient(circle at top, rgba(15,118,110,0.12) 0%, rgba(241,245,249,0.92) 48%, rgba(224,231,255,0.8) 100%)",
      }}
    >
      <Card
        style={{
          width: "min(440px, calc(100vw - 32px))",
          borderRadius: 24,
          boxShadow: "0 24px 60px rgba(15, 23, 42, 0.10)",
        }}
      >
        <Space direction="vertical" size="large" style={{ width: "100%" }}>
          <div>
            <Typography.Title level={2} style={{ marginBottom: 8 }}>
              后台登录
            </Typography.Title>
            <Typography.Paragraph type="secondary" style={{ marginBottom: 0 }}>
              使用管理员账号密码进入 Project Foundation 后台。
            </Typography.Paragraph>
          </div>
          {error ? <Alert type="error" showIcon message={error} /> : null}
          <Form layout="vertical" onFinish={onLogin} autoComplete="on">
            <Form.Item label="账号" name="username" rules={[{ required: true, message: "请输入账号" }]}>
              <Input autoComplete="username" placeholder="请输入管理员账号" />
            </Form.Item>
            <Form.Item label="密码" name="password" rules={[{ required: true, message: "请输入密码" }]}>
              <Input.Password autoComplete="current-password" placeholder="请输入管理员密码" />
            </Form.Item>
            <Form.Item style={{ marginBottom: 0 }}>
              <Button type="primary" htmlType="submit" block size="large" loading={loading}>
                登录
              </Button>
            </Form.Item>
          </Form>
        </Space>
      </Card>
    </div>
  );
}
