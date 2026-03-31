# OpenClaw Live 上线前检查表

## 1. 配置检查

- [ ] 已确认 `IM_GATEWAY_MODE=openclaw_live`
- [ ] 已确认 `OPENCLAW_ENABLED=true`
- [ ] 已填入真实 `OPENCLAW_SHARED_SECRET`
- [ ] 已填入真实 `OPENCLAW_BASE_URL`
- [ ] 已确认 `OPENCLAW_REQUEST_TIMEOUT_SECONDS` 符合实际网络环境
- [ ] 已明确哪些环境先保持 `OPENCLAW_OUTBOUND_ENABLED=false`
- [ ] 已确认真实目标群 ID 在 `/api/v1/bot-ops/groups` 中存在
- [ ] 已确认 `VITE_API_BASE` 指向本次联调后端地址

## 2. 联调检查

- [ ] FAQ 消息联调通过：不建 lead，返回 FAQ 回复
- [ ] 高意向需求联调通过：成功创建 lead
- [ ] 成员入群联调通过：生成 4 条欢迎任务
- [ ] 欢迎任务调度通过：到期任务可执行
- [ ] 播报联调通过：成功创建并发送 Markdown 播报
- [ ] 错签名验证通过：非法请求被 `401` 拒绝
- [ ] `/console` 能看到当前 live 状态、线索、任务、播报记录
- [ ] `scripts/openclaw-live-smoke-test.ps1` 跑通

## 3. 运维检查

- [ ] 已确认谁负责观察后端日志
- [ ] 已确认谁负责观察 `/console`
- [ ] 已确认 OpenClaw 出站失败时的处理人
- [ ] 已确认异常时是否保留 `OPENCLAW_OUTBOUND_ENABLED=false` 作为保护开关
- [ ] 已确认 mock 回退步骤可执行
- [ ] 已确认回退后会重新跑 smoke test 验证 mock 正常

## 4. 发布检查

- [ ] 已确认谁负责切环境变量
- [ ] 已确认谁负责重启 API
- [ ] 已确认谁负责真实企微群消息验证
- [ ] 已确认谁负责 FAQ 首条验证
- [ ] 已确认谁负责真实播报验证
- [ ] 已确认真实联调窗口时间与回滚窗口

## 5. 回退步骤

- [ ] 改回 `IM_GATEWAY_MODE=mock`
- [ ] 关闭 `OPENCLAW_OUTBOUND_ENABLED`
- [ ] 重启 API
- [ ] 验证 `/api/v1/system/config` 已回到 `mock`
- [ ] 用现有 smoke test 或 mock webhook 测试确认核心链路恢复
