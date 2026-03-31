# 集成路线图

## 一期：MVP 基础能力

- mock webhook 输入
- mock AI 分类器
- mock IM 回复网关
- 内存存储
- 后台查看 `leads / events / health`
- 零构建控制台 `/console`

## 二期：真实接入与基础持久化

- 接入真实 OpenClaw / 企业微信消息输入
- 接入成员入群与成员事件
- 接入 PostgreSQL / Redis
- 接入对象存储
- 增加规则配置持久化

## 三期：业务增强

- 接入会话内容存档
- 增加敏感词告警
- 增加匹配引擎和供应商档案
- 增加合规审计与运营看板

## 当前阶段

当前仓库已经完成：

- `mock` / `openclaw_live` 双模式切换
- OpenClaw 入站事件映射到现有内部契约
- FAQ、欢迎任务、需求播报在 live 模式下的真实出站链路
- 本地 OpenClaw live smoke test

当前正在收口：

- 真实环境配置模板
- 联调 Runbook
- 上线前检查表
