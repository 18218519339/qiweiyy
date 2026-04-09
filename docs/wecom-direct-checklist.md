# 企微客户私聊欢迎 Checklist

## 启动前

- [ ] 已配置 `IM_GATEWAY_MODE=wecom_direct`
- [ ] 已配置 `WECOM_ENABLED=true`
- [ ] 已配置 `WECOM_CUSTOMER_WELCOME_ENABLED=true`
- [ ] 已配置 `WECOM_GROUP_MASS_ENABLED=true`
- [ ] 已配置 `WECOM_CORP_ID`
- [ ] 已配置 `WECOM_AGENT_ID`
- [ ] 已配置 `WECOM_SECRET`
- [ ] 已配置 `WECOM_TOKEN`
- [ ] 已配置 `WECOM_AES_KEY`
- [ ] 已配置 `ADMIN_USERNAME`
- [ ] 已配置 `ADMIN_PASSWORD`
- [ ] 已配置 `ADMIN_SESSION_SECRET`

## 公开入口

- [ ] 本地 `GET /api/v1/health` 正常
- [ ] 本地 `GET /api/v1/system/config` 显示 `wecom_direct`
- [ ] 本地 `GET /api/v1/public/group-directory` 正常
- [ ] 本地 `GET /directory/groups` 可打开
- [ ] Tunnel 地址的 `/api/v1/health` 正常
- [ ] Tunnel 地址的 `/api/v1/system/config` 正常
- [ ] Tunnel 地址的 `/api/v1/integrations/wecom/callback` 不再是 `404`
- [ ] 当前公网地址已同步到企微后台

## 企微后台

- [ ] 已在自建应用里配置企业可信 IP
- [ ] 已在自建应用里配置开发者接口 URL
- [ ] 已配置 `Token`
- [ ] 已配置 `EncodingAESKey`
- [ ] 开发者接口保存成功
- [ ] 当前自建应用已具备客户联系相关权限
- [ ] 已确认可接收 `change_external_contact` / `add_external_contact`
- [ ] 已确认可调用 `send_welcome_msg`

## 群目录配置

- [ ] 已在后台维护群导航入口
- [ ] 每个群入口都已填写群名称、B/C 分组、品类标签、排序
- [ ] 每个群入口都已填写二维码图片 URL
- [ ] 首批需要开放的群入口均已启用
- [ ] `/directory/groups` 页面能展示启用中的群二维码

## 联调验收

- [ ] 真实客户添加企微后，回调能打进系统
- [ ] `/api/v1/events` 出现 `external_contact_added`
- [ ] `/api/v1/events` 出现 `customer_welcome_sent` 或 `customer_welcome_failed`
- [ ] `/api/v1/bot-ops/welcome-tasks` 生成 1 条客户欢迎任务
- [ ] 任务字段包含 `landing_page_url`
- [ ] 任务字段包含 `welcome_code_present`
- [ ] 有效 `welcome_code` 时任务状态变为 `sent`
- [ ] 缺少或失效 `welcome_code` 时任务状态变为 `failed`
- [ ] `/console` 能看到客户欢迎状态和失败原因
- [ ] 客户收到的首条欢迎语中包含群导航页 `/directory/groups`

## 成功标准

- [ ] 系统欢迎链路是“客户添加后立即私聊欢迎”
- [ ] 群内新人欢迎不再生成欢迎任务
- [ ] 群成员加入事件只保留审计日志，不再触发欢迎发送
- [ ] 需求播报仍可继续使用原有群发链路

## 回退

- [ ] 已确认如何切回 `mock`
- [ ] 已确认如何切回 `openclaw_live`
