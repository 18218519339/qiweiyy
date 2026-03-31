# OpenClaw Live 真实联调 Runbook

## 目标

这份 Runbook 用于把当前后端切换到 `openclaw_live` 模式，并完成 4 条核心链路联调：

1. FAQ 消息
2. 高意向需求建 lead
3. 成员入群欢迎任务
4. 错签名拦截

当前优先使用后端零构建控制台 `/console` 和 API 作为观察入口，不依赖 React 前端。

## 必填环境变量

启动前至少配置以下变量：

```powershell
$env:IM_GATEWAY_MODE = "openclaw_live"
$env:OPENCLAW_ENABLED = "true"
$env:OPENCLAW_SHARED_SECRET = "your-shared-secret"
$env:OPENCLAW_BASE_URL = "https://your-openclaw-host"
$env:OPENCLAW_OUTBOUND_ENABLED = "false"
$env:OPENCLAW_REQUEST_TIMEOUT_SECONDS = "5.0"
```

说明：

- `OPENCLAW_SHARED_SECRET`：本系统与 OpenClaw 约定的签名密钥
- `OPENCLAW_BASE_URL`：OpenClaw 出站动作接收地址
- `OPENCLAW_OUTBOUND_ENABLED`：
  - 本地演练建议先为 `false`
  - 真实联调确认入站正常后再改为 `true`

## 启动命令

建议使用独立端口，例如 `8003`：

```powershell
cd C:\Users\Admin\Desktop\qiweikaifa\project-foundation\apps\api-server
python -m uvicorn app.main:app --port 8003
```

## 启动后验证

### 1. 系统配置

```powershell
Invoke-RestMethod "http://127.0.0.1:8003/api/v1/system/config"
```

应至少确认：

- `im_gateway_mode = openclaw_live`
- `openclaw_enabled = true`

### 2. 控制台

打开：

- `http://127.0.0.1:8003/console`

应能看到：

- 网关模式
- OpenClaw 接入开关
- OpenClaw 出站开关

## 烟测脚本

仓库已提供现成脚本：

- [scripts/openclaw-live-smoke-test.ps1](C:/Users/Admin/Desktop/qiweikaifa/project-foundation/scripts/openclaw-live-smoke-test.ps1)

调用方式：

```powershell
cd C:\Users\Admin\Desktop\qiweikaifa\project-foundation
.\scripts\openclaw-live-smoke-test.ps1 -BaseUrl "http://127.0.0.1:8003" -Secret "your-shared-secret"
```

脚本会自动验证：

1. `/api/v1/system/config`
2. FAQ 事件不建 lead
3. 高意向需求创建 lead
4. 成员入群生成 4 条欢迎任务
5. 错签名被拒绝

## 手工联调步骤

### FAQ 事件

预期：

- `lead = null`
- `bot_action.create_lead = false`

### 高意向需求事件

预期：

- 创建 `CPU-*` 或对应品类 lead
- `/console` 线索池可见

### 成员入群事件

预期：

- 生成 4 条欢迎任务
- `/api/v1/bot-ops/welcome-tasks` 可见

### 播报联调

先用消息创建 lead，再调用：

```powershell
Invoke-RestMethod `
  -Uri "http://127.0.0.1:8003/api/v1/bot-ops/broadcasts" `
  -Method Post `
  -ContentType "application/json" `
  -Body '{"lead_id":"CPU-260331-001-B","group_id":"group-cpu-east"}'
```

预期：

- 返回 `status = sent` 或 `queued`
- `/console` 播报记录可见

### 错签名验证

预期：

- 返回 `401`
- `detail = invalid openclaw signature`

## 常见失败排查

### 1. 签名错误

表现：

- `401 invalid openclaw signature`

检查：

- `OPENCLAW_SHARED_SECRET` 是否一致
- 本地签名算法是否仍是 HMAC-SHA256
- 请求体是否在签名前被改写

### 2. Base URL 错误

表现：

- 入站正常，出站失败
- 审计日志里出现 OpenClaw 出站失败

检查：

- `OPENCLAW_BASE_URL` 是否正确
- 目标地址是否可访问
- 反向代理是否允许 `/outbound/*`

### 3. 出站未开启

表现：

- 入站正常
- FAQ / 播报 / 欢迎消息没有真正发出

检查：

- `OPENCLAW_OUTBOUND_ENABLED` 是否仍为 `false`

### 4. 目标群 ID 不存在

表现：

- 播报创建失败或发送失败

检查：

- `group_id` 是否是系统内已有群
- `/api/v1/bot-ops/groups` 是否能查到目标群

### 5. 控制台看不到 live 状态

表现：

- `/console` 里仍显示 Mock

检查：

- 是否重启了后端
- `/api/v1/system/config` 实际返回值是什么

## 真实联调前的切换建议

1. 先用 `OPENCLAW_OUTBOUND_ENABLED=false` 验证入站
2. 再打开 `OPENCLAW_OUTBOUND_ENABLED=true`
3. 用 FAQ 先做最轻量验证
4. 再验证 lead、欢迎任务和播报

## 回退方法

如果真实联调出问题，按以下顺序回退：

```powershell
$env:IM_GATEWAY_MODE = "mock"
$env:OPENCLAW_OUTBOUND_ENABLED = "false"
```

然后重启 API，再重新运行：

```powershell
.\scripts\openclaw-live-smoke-test.ps1 -BaseUrl "http://127.0.0.1:8003" -Secret "your-shared-secret"
```

如果只是要恢复 mock 回归，可改回普通 mock 启动命令并使用现有 webhook 手工测试。
