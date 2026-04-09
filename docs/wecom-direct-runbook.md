# 企微客户私聊欢迎 Runbook

## 目标

验证 `wecom_direct` 模式下的新链路：

- 新客户添加企业微信后触发 `change_external_contact` / `add_external_contact`
- 系统立即发送一条私聊欢迎语
- 欢迎语中附带公开群导航页 `/directory/groups`
- 欢迎任务在系统侧记录为 `sent` 或 `failed`

当前链路不再创建“待企微确认发送”的客户群欢迎群发。

## 本轮范围

- 只处理新客户添加后的私聊欢迎
- 群内新人欢迎已停用
- 群导航页只展示二维码，不提供直接入群链接
- 群二维码由后台群目录配置维护
- 需求播报仍保留原有群发能力

## 必填环境变量

```powershell
$env:IM_GATEWAY_MODE = "wecom_direct"
$env:WECOM_ENABLED = "true"
$env:WECOM_CUSTOMER_WELCOME_ENABLED = "true"
$env:WECOM_GROUP_MASS_ENABLED = "true"
$env:WECOM_CORP_ID = "wx-your-corp-id"
$env:WECOM_AGENT_ID = "1000002"
$env:WECOM_SECRET = "your-app-secret"
$env:WECOM_TOKEN = "your-random-token"
$env:WECOM_AES_KEY = "your-43-char-aes-key"

$env:ADMIN_USERNAME = "admin"
$env:ADMIN_PASSWORD = "replace-with-strong-password"
$env:ADMIN_SESSION_SECRET = "replace-with-long-random-session-secret"
```

## 启动方式

后端：

```powershell
cd C:\Users\Admin\Desktop\project-foundation-committed\apps\api-server
python -m uvicorn app.main:app --port 8002
```

前端：

```powershell
cd C:\Users\Admin\Desktop\project-foundation-committed\apps\admin-web
npm.cmd run dev -- --host 127.0.0.1 --port 5178
```

## 本地验证

先确认：

- `http://127.0.0.1:8002/api/v1/health`
- `http://127.0.0.1:8002/api/v1/system/config`
- `http://127.0.0.1:5178`
- `http://127.0.0.1:8002/directory/groups`

`/api/v1/system/config` 至少应显示：

- `im_gateway_mode = wecom_direct`
- `wecom_enabled = true`
- `wecom_callback_configured = true`
- `wecom_customer_welcome_enabled = true`

## 企微后台配置

### 1. 开发者接口

- URL：`https://<your-domain>/api/v1/integrations/wecom/callback`
- Token：与 `WECOM_TOKEN` 一致
- EncodingAESKey：与 `WECOM_AES_KEY` 一致
- 模式：安全模式

### 2. 客户联系权限

确认当前自建应用具备客户联系接口权限，并可调用：

- `change_external_contact` 回调
- `send_welcome_msg` 发送新客户欢迎语

### 3. 群目录配置

登录后台，在机器人运营台维护群目录：

- 群名称
- B/C 分组
- 品类标签
- 二维码图片 URL
- 排序与启用状态

## 联调观察面

按这个顺序查看：

1. `GET /api/v1/system/config`
2. `GET /api/v1/events`
3. `GET /api/v1/bot-ops/welcome-tasks`
4. `GET /api/v1/public/group-directory`
5. `GET /directory/groups`

关键判定标准：

- `/events` 出现 `external_contact_added`
- `/events` 出现 `customer_welcome_sent` 或 `customer_welcome_failed`
- `/bot-ops/welcome-tasks` 返回客户欢迎任务
- 任务字段里包含 `landing_page_url`
- 公开页 `/directory/groups` 能看到已启用群入口

## 常见排查

### 1. 回调没有进系统

优先检查：

- 企微后台开发者接口 URL 是否已更新
- 当前公网地址是否可访问 `/api/v1/integrations/wecom/callback`
- 签名、Token、AES Key 是否一致

### 2. 有回调但欢迎任务失败

优先检查：

- 回调里是否带 `welcome_code`
- `WECOM_CUSTOMER_WELCOME_ENABLED` 是否为 `true`
- `send_welcome_msg` 权限是否已开
- `/bot-ops/welcome-tasks` 中的 `last_error`

### 3. 客户能收到欢迎语但群页打不开

优先检查：

- 欢迎语里的 `landing_page_url` 是否指向正确域名
- `/directory/groups` 是否已发布到公网可访问地址
- 群目录二维码 URL 是否可直接打开
