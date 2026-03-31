# Architecture

## 核心定位

本工程是“机器人前台 + 轻后台 + 适配层封装”的 MVP 基地。

## 结构原则

- 一个后端主服务承载核心业务
- 一个轻后台提供最小运营可视化
- 第三方能力全部经适配层注入
- 一期默认内存存储 + mock 分类
- 二期切换真实 PostgreSQL、Redis、企微和会话存档

## 核心链路

1. 外部消息进入 webhook
2. 消息标准化为 `InboundMessage`
3. AI 分类器输出 `ClassificationResult`
4. 规则决定 FAQ / 人工复核 / 创建线索
5. 机器人动作返回前台，线索与事件沉淀到后台
