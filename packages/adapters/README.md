# Adapters Package

适配层负责隔离第三方系统：

- `im_gateway`
- `ai_classifier`
- `storage`
- `scheduler`

一期默认使用 mock / webhook 适配器，二期可逐步替换为真实企业微信、OpenClaw、MinIO、Redis 实现。
