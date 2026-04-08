# 开发环境启动说明

## 依赖

- Python 3.12+
- Node 20+
- npm 10+
- Docker Desktop

## 推荐启动顺序

Windows 下优先先跑预检，再分别启动基础设施、后端和前端：

```bat
scripts\doctor.cmd all
scripts\start-infra.cmd
scripts\start-api.cmd
scripts\start-admin.cmd
```

如果要一次拉起，也可以使用：

```bat
scripts\start-all.cmd
```

## 为什么优先使用 `cmd`

这套工程在 Windows 下已经遇到过典型的 PowerShell 环境污染问题：同一个会话里同时存在 `Path` 和 `PATH` 时，`Start-Process` 可能直接失败。默认建议是：

- 能用 `cmd` 就不用当前 PowerShell 会话拉后台
- 发现环境异常时，不在当前 PowerShell 会话里继续修补
- 直接打开新的 `cmd.exe` 窗口，重新运行 `scripts\doctor.cmd`

## 预检脚本

`scripts\doctor.cmd` 支持以下目标：

```bat
scripts\doctor.cmd api
scripts\doctor.cmd admin
scripts\doctor.cmd infra
scripts\doctor.cmd all
```

预检会检查：

- 当前 PowerShell 会话是否存在 `Path/PATH` 冲突
- `python` / `node` / `npm.cmd` / `docker` 是否可执行
- Docker Desktop 引擎是否已启动
- `node_modules\esbuild` 是否可直接启动
- `8000` / `5173` / `5432` / `6379` 等常用端口是否被占用

## 后端启动与验证

```bat
cd apps\api-server
python -m uvicorn app.main:app --reload
```

验证方式：

- 健康检查：`http://127.0.0.1:8000/api/v1/health`
- 零构建控制台：`http://127.0.0.1:8000/console`

提示：后端是前台常驻进程，命令不退出不代表卡死。

## 前端启动与验证

```bat
cd apps\admin-web
npm.cmd install
npm.cmd run dev -- --host 127.0.0.1
```

验证方式：

- 前端地址：`http://127.0.0.1:5173`
- 如果报 `spawn EPERM`，先跑 `scripts\doctor.cmd admin`

推荐排查顺序：

1. 直接验证 `esbuild` 是否可执行
2. 删除 `node_modules` 与锁文件后重装
3. 清理 npm cache
4. 检查 Windows Defender / 杀软 / 企业安全策略是否拦截 `node` 或 `esbuild`
5. 将项目目录迁出高限制路径，或加入白名单

## 基础设施

```bat
cd infra
docker compose up -d
```

如果失败，优先确认 Docker Desktop 已启动，再重新执行。

## 环境变量

复制 [infra/env.example](C:/Users/Admin/Desktop/qiweikaifa/project-foundation/infra/env.example) 为本地 `.env` 或本地环境变量来源文件，再按需要覆盖数据库、Redis、API 地址和 OpenClaw 配置。

## OpenClaw Live 启动方式

如果要切到真实 OpenClaw 联调模式，至少要配置以下环境变量：

```powershell
$env:IM_GATEWAY_MODE = "openclaw_live"
$env:OPENCLAW_ENABLED = "true"
$env:OPENCLAW_SHARED_SECRET = "your-shared-secret"
$env:OPENCLAW_BASE_URL = "https://your-openclaw-host"
$env:OPENCLAW_OUTBOUND_ENABLED = "false"
$env:OPENCLAW_REQUEST_TIMEOUT_SECONDS = "5.0"
```

然后启动后端：

```powershell
cd apps\api-server
python -m uvicorn app.main:app --port 8003
```

启动后先验证：

- `http://127.0.0.1:8003/api/v1/system/config`
- `http://127.0.0.1:8003/console`

其中 `/api/v1/system/config` 至少应显示：

- `im_gateway_mode = openclaw_live`
- `openclaw_enabled = true`

更多真实联调步骤见 [openclaw-live-runbook.md](C:/Users/Admin/Desktop/qiweikaifa/project-foundation/docs/openclaw-live-runbook.md)。

## 企业微信直连接入启动方式

如果要切到企业微信客户群事件直连接入模式，至少要配置以下环境变量：

```powershell
$env:IM_GATEWAY_MODE = "wecom_direct"
$env:WECOM_ENABLED = "true"
$env:WECOM_CORP_ID = "wx-your-corp-id"
$env:WECOM_AGENT_ID = "1000002"
$env:WECOM_SECRET = "your-wecom-app-secret"
$env:WECOM_TOKEN = "your-random-token"
$env:WECOM_AES_KEY = "your-43-char-aes-key"
```

然后启动后端：

```powershell
cd apps\api-server
python -m uvicorn app.main:app --port 8000
```

启动后先验证：

- `http://127.0.0.1:8000/api/v1/system/config`
- `http://127.0.0.1:8000/api/v1/integrations/wecom/callback`

其中 `/api/v1/system/config` 至少应显示：

- `im_gateway_mode = wecom_direct`
- `wecom_enabled = true`
- `wecom_callback_configured = true`

如果还要配置公网回调地址，再继续验证：

- `https://confident-configuring-specifically-citizen.trycloudflare.com/api/v1/health`
- `https://confident-configuring-specifically-citizen.trycloudflare.com/api/v1/system/config`
- `https://confident-configuring-specifically-citizen.trycloudflare.com/api/v1/integrations/wecom/callback`

完整联调步骤见 [wecom-direct-runbook.md](C:/Users/Admin/Desktop/project-foundation-committed/docs/wecom-direct-runbook.md) 和 [wecom-direct-checklist.md](C:/Users/Admin/Desktop/project-foundation-committed/docs/wecom-direct-checklist.md)。
