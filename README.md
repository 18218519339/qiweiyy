# Project Foundation

这是“招财猫-企微”项目的 MVP 基础工程。

## 当前目标

当前阶段优先打通：

- 企微客户群成员事件入站
- 线索沉淀与状态流转
- 欢迎任务调度与企微待确认群发
- 后台运营台、事件流和健康检查

## 目录结构

```text
project-foundation/
  apps/
    api-server/
    admin-web/
  packages/
    contracts/
    adapters/
  infra/
  docs/
  scripts/
```

## 当前能力

- FastAPI webhook 与最小后台 API
- `mock`、`openclaw_live`、`wecom_direct` 三种集成模式
- 轻量 React + Vite 后台
- 零构建 `/console`
- 管理员账号密码登录门禁
- Windows `cmd` 启动脚本与 `doctor.cmd` 预检

## Windows 启动方式

Windows 下默认先跑预检，再启动服务。推荐顺序：

```bat
scripts\doctor.cmd all
scripts\start-infra.cmd
scripts\start-api.cmd
scripts\start-admin.cmd
```

也可以直接一键拉起：

```bat
scripts\start-all.cmd
```

## 管理员登录配置

启动前请先在环境变量中配置后台管理员账号：

```env
ADMIN_USERNAME=admin
ADMIN_PASSWORD=replace-with-strong-password
ADMIN_SESSION_SECRET=replace-with-long-random-session-secret
```

如果缺少这些配置，API 会直接拒绝启动，避免后台在未设门禁时暴露出来。

## 开发说明

- 如果当前 PowerShell 会话存在 `Path/PATH` 冲突，不要继续在这个 PowerShell 里硬拉服务
- 优先打开一个新的 `cmd.exe` 窗口，再运行 `scripts\doctor.cmd`
- 前端必须在 `apps/admin-web` 下通过 `npm.cmd` 启动，不建议直接用 `npm.ps1`
- 后端是常驻进程，命令不退出不代表卡死
- 是否启动成功，以端口监听和健康检查为准，而不是以命令是否结束为准

## 验证方式

- 后端健康检查：`http://127.0.0.1:8000/api/v1/health`
- 控制台入口：`http://127.0.0.1:8000/console`
- 前端开发地址：`http://127.0.0.1:5173`

如果前端出现 `spawn EPERM`，优先执行：

```bat
scripts\doctor.cmd admin
```

它会先检查 `node`、`npm.cmd`、`esbuild` 和 `5173` 端口，再给出下一步修复提示。

## 企微欢迎链路

当前真实业务欢迎链路已经切到：

- 客户进群
- 系统生成 1 条欢迎任务
- 调度创建企微待确认群发
- 企微侧确认后成功发送

系统侧的成功状态为：

- `queued_confirmation`

详细联调说明见：

- `docs/wecom-direct-runbook.md`
- `docs/wecom-direct-checklist.md`
