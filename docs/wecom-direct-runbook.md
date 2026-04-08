# 企微客户群事件直连接入 Runbook

## 目标

这份 Runbook 用于把后端切换到 `wecom_direct` 模式，并验证“客户群成员变更事件 -> 系统入站 -> 欢迎任务生成”的最小闭环。

## 本轮范围

- 只接客户群成员变更 / 入群事件
- 只验证事件入站、事件流可见、欢迎任务生成
- 不读取客户群聊天内容
- 不向客户群回写消息
- 不向内部成员发应用消息

## 必填环境变量

```powershell
$env:IM_GATEWAY_MODE = "wecom_direct"
$env:WECOM_ENABLED = "true"
$env:WECOM_CORP_ID = "wx-your-corp-id"
$env:WECOM_AGENT_ID = "1000002"
$env:WECOM_SECRET = "your-app-secret"
$env:WECOM_TOKEN = "your-random-token"
$env:WECOM_AES_KEY = "your-43-char-aes-key"
```

## 启动方式

```powershell
cd C:\Users\Admin\Desktop\project-foundation-committed\apps\api-server
python -m uvicorn app.main:app --port 8000
```

## 本地验证

先确认：

- `http://127.0.0.1:8000/api/v1/health`
- `http://127.0.0.1:8000/api/v1/system/config`

其中 `/api/v1/system/config` 至少应显示：

- `im_gateway_mode = wecom_direct`
- `wecom_enabled = true`
- `wecom_callback_configured = true`

## 公网验证

本轮默认使用 Cloudflare Tunnel：

- `https://confident-configuring-specifically-citizen.trycloudflare.com/api/v1/health`
- `https://confident-configuring-specifically-citizen.trycloudflare.com/api/v1/system/config`
- `https://confident-configuring-specifically-citizen.trycloudflare.com/api/v1/integrations/wecom/callback`

至少要保证回调地址不再返回 `404`。

## 企微后台配置

### 1. 企业可信 IP

进入：

- `应用管理 -> 自建 -> 你的应用 -> 企业可信IP`

当前本机出口 IP 可先配置为：

- `38.99.248.134`

### 2. 开发者接口

进入：

- `应用管理 -> 自建 -> 你的应用 -> 开发者接口`

填写：

- `URL`：`https://confident-configuring-specifically-citizen.trycloudflare.com/api/v1/integrations/wecom/callback`
- `Token`：与 `WECOM_TOKEN` 一致
- `EncodingAESKey`：与 `WECOM_AES_KEY` 一致
- 模式：`安全模式`

### 3. 客户联系权限

进入：

- `客户与上下游 -> 客户联系 -> 权限配置 -> 客户联系和客户群`

确认要触发事件的内部成员已加入使用范围。

然后进入：

- `客户联系` 页面中的 `API` 入口

把当前自建应用加入：

- `可调用应用`

## 联调观察面

发生真实成员变更事件后，主要看：

- `GET /api/v1/system/config`
- `GET /api/v1/events`
- `GET /api/v1/bot-ops/welcome-tasks`
- `/console`

预期结果：

- `/events` 出现 `member_joined`
- `/welcome-tasks` 为对应成员生成 4 条任务

## 常见失败排查

### 1. 开发者接口保存失败

优先检查：

- 回调地址是否公网可达
- 回调路径是否仍是 `404`
- `Token` / `EncodingAESKey` 是否与服务端一致

### 2. 可调用应用勾选失败

优先检查：

- 企业可信 IP 是否已配置
- 是否等待了 30-60 秒生效
- 自建应用是否已配置开发者接口

### 3. 成员变更后没有任务

优先检查：

- `/events` 是否收到回调
- 事件是否被标记为 `ignored`
- `ChatId` 是否能映射到现有群组

## 回退方式

如果企微联调中断，先回退到已有链路：

```powershell
$env:IM_GATEWAY_MODE = "mock"
```

或者：

```powershell
$env:IM_GATEWAY_MODE = "openclaw_live"
```
