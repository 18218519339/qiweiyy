# 企微客户群事件直连接入 Checklist

## 启动前

- [ ] 已配置 `IM_GATEWAY_MODE=wecom_direct`
- [ ] 已配置 `WECOM_ENABLED=true`
- [ ] 已配置 `WECOM_CORP_ID`
- [ ] 已配置 `WECOM_AGENT_ID`
- [ ] 已配置 `WECOM_SECRET`
- [ ] 已配置 `WECOM_TOKEN`
- [ ] 已配置 `WECOM_AES_KEY`

## 公网入口

- [ ] 本地 `GET /api/v1/health` 正常
- [ ] 本地 `GET /api/v1/system/config` 显示 `wecom_direct`
- [ ] Tunnel 地址的 `/api/v1/health` 正常
- [ ] Tunnel 地址的 `/api/v1/system/config` 正常
- [ ] Tunnel 地址的 `/api/v1/integrations/wecom/callback` 不再是 `404`

## 企微后台

- [ ] 已在自建应用里配置企业可信 IP
- [ ] 已在自建应用里配置开发者接口 URL
- [ ] 已配置 `Token`
- [ ] 已配置 `EncodingAESKey`
- [ ] 开发者接口已保存成功
- [ ] 目标内部成员已加入客户联系和客户群使用范围
- [ ] 当前自建应用已加入客户联系 `可调用应用`

## 联调验收

- [ ] 真实客户群成员变更事件能打进系统
- [ ] `/api/v1/events` 出现对应事件
- [ ] `/api/v1/bot-ops/welcome-tasks` 生成 4 条任务
- [ ] `/console` 能看到事件与任务变化

## 回退

- [ ] 已确认如何切回 `mock`
- [ ] 已确认如何切回 `openclaw_live`
