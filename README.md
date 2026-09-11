# Project Foundation

这是“企业微信业务应用”项目的 MVP 基础工程。

## 目标

当前阶段优先打通：

- 机器人前台交互
- 线索沉淀与状态流转
- 规则、事件、健康检查的可视化
- 后续真实企微 / AI / 会话存档的扩展位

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
    images/      # README 界面截图
  scripts/
```

## 当前能力

- FastAPI webhook 与最小后台 API
- mock AI 分类器与 mock IM 网关
- 轻量 React + Vite 后台
- 契约 schema 与示例 payload
- Docker Compose 本地基础设施占位
- Windows `cmd` 启动脚本与 `doctor.cmd` 预检

## 界面预览

以下截图取自 `apps/admin-web` 运营后台的本地 `mock` 环境。

<p align="center">
  <img src="docs/images/screenshot-workbench.png" width="880" alt="运营总览 - 今日工作台">
</p>

<p align="center">
  <sub><b>运营总览 · 今日工作台</b>：顶部五个核心指标卡（线索总数、待分配、报价中、已成交、供应商数），下方为今日待处理、欢迎任务观察与最近关键事件流。</sub>
</p>

<p align="center">
  <img src="docs/images/screenshot-bot-ops.png" width="880" alt="机器人运营">
</p>

<p align="center">
  <sub><b>机器人运营</b>：FAQ 条目、活跃播报群、待审黑名单、已发播报、待处理欢迎任务五项指标；需求播报支持按线索选群组并定时发送，下方是播报群矩阵与播报记录。</sub>
</p>

<p align="center">
  <img src="docs/images/screenshot-system-readiness.png" width="880" alt="系统状态 - 企微与会话存档 readiness">
</p>

<p align="center">
  <sub><b>系统状态 · 企微与会话存档 readiness</b>：集中检查运行环境、API 前缀、网关模式、企微直连、客户欢迎语、企微群发、会话存档模式、SDK DLL 与真实拉取等就绪项。</sub>
</p>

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

关键说明：

- 如果当前 PowerShell 会话存在 `Path/PATH` 冲突，不要继续在这个 PowerShell 里硬拉服务
- 优先打开一个新的 `cmd.exe` 窗口，再运行 `scripts\doctor.cmd`
- 前端必须在 `apps/admin-web` 下通过 `npm.cmd` 启动，不建议走 `npm.ps1`
- 后端是前台常驻进程，命令不退出不代表卡死
- 成功与否以端口监听和健康检查为准，而不是以命令是否结束为准

## 验证方式

- 后端健康检查：`http://127.0.0.1:8000/api/v1/health`
- 前端开发地址：`http://127.0.0.1:5173`

如果前端出现 `spawn EPERM`，优先执行：

```bat
scripts\doctor.cmd admin
```

它会先检查 `node`、`npm.cmd`、`esbuild` 和 5173 端口，再给出下一步修复提示。

## MVP 范围

一期暂不实现：

- 会话内容存档
- 敏感词审计
- 完整匹配引擎
- 供应商全量档案管理

这些能力在正式运营后再逐步接入。
