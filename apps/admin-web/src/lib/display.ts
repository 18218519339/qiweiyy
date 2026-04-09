const leadStatusLabels: Record<string, string> = {
  pending_assignment: "待分配",
  manual_review: "待复核",
  assigned: "已分配",
  contacted: "已联系",
  spec_confirmed: "规格已确认",
  quoting: "报价中",
  negotiating: "谈判中",
  closed_won: "已成交",
  closed_lost: "已流失",
};

const eventLabels: Record<string, string> = {
  message_ingested: "消息入站",
  faq_replied: "FAQ 已回复",
  lead_created: "线索已创建",
  manual_review_queued: "进入人工复核",
  blacklist_hit: "命中黑名单",
  external_contact_added: "新客户添加事件",
  customer_welcome_sent: "私聊欢迎已发送",
  customer_welcome_failed: "私聊欢迎发送失败",
  ignored_group_welcome_disabled: "群内欢迎已停用",
  broadcast_created: "播报任务已创建",
  broadcast_sent: "播报已发送",
  scheduler_run: "调度已执行",
  lead_reviewed: "线索已复核",
  lead_status_updated: "线索状态已更新",
  wecom_event_failed: "企微事件处理失败",
  wecom_event_ignored: "企微事件已忽略",
  group_directory_created: "群目录已创建",
  group_directory_updated: "群目录已更新",
  group_directory_deleted: "群目录已删除",
};

const healthLabels: Record<string, string> = {
  ok: "运行正常",
  loading: "加载中",
};

const scoreLabels: Record<string, string> = {
  high: "高匹配",
  medium: "建议跟进",
  backup: "备选",
};

const stageLabels: Record<string, string> = {
  welcome: "欢迎语",
};

const taskStatusLabels: Record<string, string> = {
  pending: "待执行",
  sent: "已发送",
  failed: "执行失败",
  ignored: "已忽略",
  blocked: "已阻塞",
  queued: "排队中",
  draft: "草稿",
  pending_review: "待审核",
  confirmed: "已确认",
  dismissed: "已忽略",
};

export function formatLeadStatus(status: string): string {
  return leadStatusLabels[status] ?? status;
}

export function formatEventLabel(eventType: string): string {
  return eventLabels[eventType] ?? eventType;
}

export function formatHealth(status: string): string {
  return healthLabels[status] ?? status;
}

export function formatScoreLabel(label: string): string {
  return scoreLabels[label] ?? label;
}

export function formatStageLabel(stage: string): string {
  return stageLabels[stage] ?? stage;
}

export function formatTaskStatus(status: string): string {
  return taskStatusLabels[status] ?? status;
}
