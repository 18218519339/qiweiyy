# Contracts

## 核心对象

- `InboundMessage`
- `ClassificationResult`
- `LeadRecord`
- `BotAction`
- `EventLog`

## 状态流转

- `pending_assignment`
- `manual_review`
- `assigned`
- `contacted`

MVP 只覆盖最小状态集合，后续补齐执行方案中的完整状态机。

## 接口原则

- 所有外部消息先标准化
- 所有 AI 输出必须结构化
- 所有前台动作必须映射为 `BotAction`
- 所有可审计动作都进入事件日志
