export const THEMES_BY_AGE_BAND: Record<string, string[]> = {
  "3-4": ["沉与浮", "影子变变变", "声音从哪里来", "颜色变变变"],
  "4-5": ["沉与浮", "影子变变变", "磁铁吸什么", "种子发芽"],
  "5-6": ["磁铁吸什么", "种子发芽", "纸张站起来", "光与透明"],
};

export const AGE_BAND_LABELS: Record<string, string> = {
  "3-4": "3–4 岁",
  "4-5": "4–5 岁",
  "5-6": "5–6 岁",
};

export const DOMAINS = ["科学", "健康", "语言", "社会", "艺术"];

export const STATUS_LABELS: Record<string, string> = {
  draft: "草稿",
  approved: "已确认",
  archived: "已归档",
};

export const TASK_STATUS_LABELS: Record<string, string> = {
  active: "有效",
  expired: "已过期",
  revoked: "已撤销",
};

export const FEEDBACK_LABELS: Record<string, string> = {
  done: "已完成",
  partial: "部分完成",
  not_done: "未完成",
};

export const DEMO_NOTICE =
  "AI 辅助生成，需教师审核；演示内容与规则为初版草稿，待教研复核，不构成真实园所试点成果。";

export const PARENT_PRIVACY_NOTICE = "请勿填写孩子姓名、班级等个人信息。";
