import { useCallback, useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import {
  Alert,
  Button,
  Card,
  Checkbox,
  Descriptions,
  Form,
  Input,
  InputNumber,
  Popconfirm,
  Select,
  Space,
  Spin,
  Table,
  Tag,
  Typography,
  message,
} from "antd";
import type { TableColumnsType } from "antd";
import { AppHeader } from "../../components/AppHeader";
import { api } from "../../api/endpoints";
import { formatApiError } from "../../api/client";
import {
  AGE_BAND_LABELS,
  DEMO_NOTICE,
  DOMAINS,
  FEEDBACK_LABELS,
  STATUS_LABELS,
  TASK_STATUS_LABELS,
} from "../../constants";
import type {
  ActivityContent,
  ActivityDetail,
  ParentTask,
  ParentTaskCreateResponse,
} from "../../api/types";

interface EditFormValues {
  title: string;
  domain: string;
  duration_minutes: number;
  materials: string;
  steps: string;
  safety_notes: string;
  observation_indicators: string;
  home_extension: string;
}

const STATUS_COLORS: Record<string, string> = {
  draft: "gold",
  approved: "green",
  archived: "default",
};

const TASK_STATUS_COLORS: Record<string, string> = {
  active: "green",
  expired: "default",
  revoked: "red",
};

function splitList(value: string, separators: RegExp): string[] {
  return value
    .split(separators)
    .map((item) => item.trim())
    .filter(Boolean);
}

function ReadonlyContent({ content }: { content: ActivityContent }) {
  return (
    <Space direction="vertical" size={6} style={{ width: "100%" }}>
      <Typography.Text>
        <strong>标题：</strong>
        {content.title}
      </Typography.Text>
      <Typography.Text>
        <strong>领域：</strong>
        {content.domain} · <strong>时长：</strong>
        {content.duration_minutes} 分钟 · <strong>成人陪同：</strong>
        {content.requires_adult ? "是" : "否"}
      </Typography.Text>
      <div>
        <Typography.Text strong>材料：</Typography.Text>
        {content.materials.map((item) => (
          <Tag key={item}>{item}</Tag>
        ))}
      </div>
      <div>
        <Typography.Text strong>步骤：</Typography.Text>
        <ol className="list-compact">
          {content.steps.map((step, index) => (
            <li key={`${step}-${index}`}>{step}</li>
          ))}
        </ol>
      </div>
      <div>
        <Typography.Text strong>安全提示：</Typography.Text>
        <ul className="list-compact">
          {content.safety_notes.map((note, index) => (
            <li key={`${note}-${index}`}>{note}</li>
          ))}
        </ul>
      </div>
      <div>
        <Typography.Text strong>观察指标：</Typography.Text>
        <ul className="list-compact">
          {content.observation_indicators.map((item, index) => (
            <li key={`${item}-${index}`}>{item}</li>
          ))}
        </ul>
      </div>
      <Typography.Paragraph style={{ marginBottom: 0 }}>
        <strong>家庭延伸：</strong>
        {content.home_extension}
      </Typography.Paragraph>
      <Typography.Text type="secondary" className="muted-text">
        来源：{content.sources.join("、")}
      </Typography.Text>
    </Space>
  );
}

export default function TeacherActivityDetailPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [form] = Form.useForm<EditFormValues>();
  const [activity, setActivity] = useState<ActivityDetail | null>(null);
  const [tasks, setTasks] = useState<ParentTask[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [approving, setApproving] = useState(false);
  const [archiving, setArchiving] = useState(false);
  const [warningsAcknowledged, setWarningsAcknowledged] = useState(false);
  const [creatingTask, setCreatingTask] = useState(false);
  const [revokingId, setRevokingId] = useState<string | null>(null);
  const [createdLink, setCreatedLink] = useState<ParentTaskCreateResponse | null>(null);

  const fillForm = useCallback(
    (detail: ActivityDetail) => {
      const content = detail.current_version?.content;
      if (!content) return;
      form.setFieldsValue({
        title: content.title,
        domain: content.domain,
        duration_minutes: content.duration_minutes,
        materials: content.materials.join("，"),
        steps: content.steps.join("\n"),
        safety_notes: content.safety_notes.join("\n"),
        observation_indicators: content.observation_indicators.join("\n"),
        home_extension: content.home_extension,
      });
    },
    [form],
  );

  const refreshTasks = useCallback(async (activityId: string) => {
    const response = await api.listParentTasks(activityId);
    setTasks(response.tasks);
  }, []);

  const load = useCallback(async () => {
    if (!id) return;
    setLoading(true);
    setError(null);
    try {
      const detail = await api.getActivity(id);
      setActivity(detail);
      setWarningsAcknowledged(false);
      fillForm(detail);
      await refreshTasks(id);
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setLoading(false);
    }
  }, [fillForm, id, refreshTasks]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleSave = async (values: EditFormValues) => {
    if (!id) return;
    setSaving(true);
    setError(null);
    try {
      const detail = await api.updateActivity(id, {
        title: values.title,
        domain: values.domain,
        duration_minutes: Number(values.duration_minutes),
        materials: splitList(values.materials, /[,，\n]/),
        steps: splitList(values.steps, /\n/),
        safety_notes: splitList(values.safety_notes, /\n/),
        observation_indicators: splitList(values.observation_indicators, /\n/),
        home_extension: values.home_extension,
      });
      setActivity(detail);
      setWarningsAcknowledged(false);
      fillForm(detail);
      await refreshTasks(id);
      message.success("草稿已保存，已生成新版本并重新审核");
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setSaving(false);
    }
  };

  const handleApprove = async () => {
    if (!id || !activity) return;
    const warnings = activity.latest_safety_review?.warnings ?? [];
    if (warnings.length > 0 && !warningsAcknowledged) {
      setError("请先勾选“我已确认以上安全警告”，再确认活动。");
      return;
    }
    setApproving(true);
    setError(null);
    try {
      const detail = await api.approveActivity(id, warningsAcknowledged);
      setActivity(detail);
      message.success("活动已确认");
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setApproving(false);
    }
  };

  const handleArchive = async () => {
    if (!id) return;
    setArchiving(true);
    setError(null);
    try {
      const detail = await api.archiveActivity(id);
      setActivity(detail);
      message.success("活动已归档");
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setArchiving(false);
    }
  };

  const handleCreateTask = async () => {
    if (!id) return;
    setCreatingTask(true);
    setError(null);
    try {
      const response = await api.createParentTask(id);
      setCreatedLink(response);
      await refreshTasks(id);
      message.success("家长任务已创建，请立即复制链接（仅显示一次）");
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setCreatingTask(false);
    }
  };

  const handleRevoke = async (taskId: string) => {
    if (!id) return;
    setRevokingId(taskId);
    setError(null);
    try {
      await api.revokeParentTask(taskId);
      await refreshTasks(id);
      message.success("家长任务已撤销");
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setRevokingId(null);
    }
  };

  const fullLink =
    createdLink && typeof window !== "undefined"
      ? `${window.location.origin}${createdLink.url}`
      : "";

  const taskColumns: TableColumnsType<ParentTask> = [
    {
      title: "任务 ID",
      dataIndex: "id",
      key: "id",
      width: 180,
    },
    {
      title: "状态",
      dataIndex: "status",
      key: "status",
      render: (value: string) => (
        <Tag color={TASK_STATUS_COLORS[value] ?? "default"}>
          {TASK_STATUS_LABELS[value] ?? value}
        </Tag>
      ),
    },
    {
      title: "过期时间",
      dataIndex: "expires_at",
      key: "expires_at",
      render: (value: string) =>
        value ? new Date(value).toLocaleString() : "-",
    },
    {
      title: "最新反馈",
      key: "feedback",
      render: (_, record) =>
        record.feedback ? (
          <span>
            {FEEDBACK_LABELS[record.feedback.status] ?? record.feedback.status}
            {record.feedback.feedback_text
              ? `：${record.feedback.feedback_text}`
              : ""}
          </span>
        ) : (
          <Typography.Text type="secondary">暂无反馈</Typography.Text>
        ),
    },
    {
      title: "操作",
      key: "actions",
      render: (_, record) =>
        record.status === "revoked" ? (
          <Typography.Text type="secondary">已撤销</Typography.Text>
        ) : (
          <Popconfirm
            title="确认撤销该家长任务？"
            onConfirm={() => void handleRevoke(record.id)}
            okText="撤销"
            cancelText="取消"
          >
            <Button
              size="small"
              danger
              loading={revokingId === record.id}
            >
              撤销
            </Button>
          </Popconfirm>
        ),
    },
  ];

  if (loading && !activity) {
    return (
      <div>
        <AppHeader title="活动详情" />
        <div className="page-container" style={{ textAlign: "center", padding: 64 }}>
          <Spin size="large" />
        </div>
      </div>
    );
  }

  if (!activity) {
    return (
      <div>
        <AppHeader title="活动详情" />
        <div className="page-container">
          {error ? (
            <Alert type="error" showIcon message={error} style={{ marginBottom: 16 }} />
          ) : null}
          <Card>
            <Button onClick={() => navigate("/teacher/activities")}>
              返回活动列表
            </Button>
          </Card>
        </div>
      </div>
    );
  }

  const content = activity.current_version?.content ?? null;
  const review = activity.latest_safety_review;
  const isDraft = activity.status === "draft";
  const warnings = review?.warnings ?? [];

  return (
    <div>
      <AppHeader
        title="活动详情 / 审核 / 家长任务"
        extra={
          <Space wrap>
            <Button onClick={() => navigate("/teacher/activities")}>
              返回活动列表
            </Button>
            <Button
              onClick={() => navigate(`/teacher/classes/${activity.class_id}`)}
            >
              班级匿名汇总
            </Button>
          </Space>
        }
      />
      <div className="page-container">
        <Alert
          type="info"
          showIcon
          message={DEMO_NOTICE}
          style={{ marginBottom: 16 }}
        />
        {error ? (
          <Alert
            type="error"
            showIcon
            message={error}
            closable
            onClose={() => setError(null)}
            style={{ marginBottom: 16 }}
          />
        ) : null}

        <Card title={activity.title} className="page-card">
          <Descriptions column={{ xs: 1, sm: 2, lg: 3 }} size="small">
            <Descriptions.Item label="状态">
              <Tag color={STATUS_COLORS[activity.status] ?? "default"}>
                {STATUS_LABELS[activity.status] ?? activity.status}
              </Tag>
            </Descriptions.Item>
            <Descriptions.Item label="主题">{activity.theme}</Descriptions.Item>
            <Descriptions.Item label="年龄段">
              {AGE_BAND_LABELS[activity.age_band] ?? activity.age_band}
            </Descriptions.Item>
            <Descriptions.Item label="当前版本">
              {activity.current_version
                ? `版本 ${activity.current_version.version_no}`
                : "-"}
            </Descriptions.Item>
            <Descriptions.Item label="确认时间">
              {activity.approved_at
                ? new Date(activity.approved_at).toLocaleString()
                : "-"}
            </Descriptions.Item>
            <Descriptions.Item label="归档时间">
              {activity.archived_at
                ? new Date(activity.archived_at).toLocaleString()
                : "-"}
            </Descriptions.Item>
          </Descriptions>
          {review ? (
            <Space direction="vertical" size={8} style={{ width: "100%" }}>
              <Typography.Text>
                <strong>最新安全审核：</strong>
                <Tag color={review.status === "passed" ? "green" : "red"}>
                  {review.status === "passed" ? "通过" : "阻断"}
                </Tag>
                规则版本：{review.engine_version} · 警告已确认：
                {review.warnings_acknowledged ? "是" : "否"}
              </Typography.Text>
              {review.blocked_rules.length > 0 ? (
                <Alert
                  type="error"
                  showIcon
                  message="硬阻断规则"
                  description={
                    <ul className="list-compact">
                      {review.blocked_rules.map((rule) => (
                        <li key={rule.rule_id}>
                          {rule.rule_id}：{rule.message}
                        </li>
                      ))}
                    </ul>
                  }
                />
              ) : null}
              {warnings.length > 0 ? (
                <Alert
                  type="warning"
                  showIcon
                  message="安全警告（确认活动前需显式确认）"
                  description={
                    <ul className="list-compact">
                      {warnings.map((rule) => (
                        <li key={rule.rule_id}>
                          {rule.rule_id}：{rule.message}
                        </li>
                      ))}
                    </ul>
                  }
                />
              ) : null}
            </Space>
          ) : null}
        </Card>

        <Card
          title={isDraft ? "编辑草稿（保存后生成新版本并重新审核）" : "活动内容（只读）"}
          className="page-card"
        >
          {isDraft ? (
            <Form<EditFormValues>
              form={form}
              layout="vertical"
              onFinish={handleSave}
            >
              <Form.Item
                label="活动标题"
                name="title"
                rules={[{ required: true, message: "请输入标题" }]}
              >
                <Input maxLength={40} showCount />
              </Form.Item>
              <Space wrap size="middle">
                <Form.Item
                  label="领域"
                  name="domain"
                  rules={[{ required: true }]}
                >
                  <Select
                    style={{ width: 140 }}
                    options={DOMAINS.map((value) => ({ value, label: value }))}
                  />
                </Form.Item>
                <Form.Item
                  label="时长（分钟，5–30）"
                  name="duration_minutes"
                  rules={[{ required: true }]}
                >
                  <InputNumber min={5} max={30} />
                </Form.Item>
                <Form.Item label="成人陪同">
                  <Tag color="green">必须为是（P0 固定）</Tag>
                </Form.Item>
              </Space>
              <Form.Item
                label="材料（逗号分隔）"
                name="materials"
                rules={[{ required: true }]}
              >
                <Input placeholder="透明塑料盆，清水，大块塑料积木" />
              </Form.Item>
              <Form.Item
                label="步骤（每行一步）"
                name="steps"
                rules={[{ required: true }]}
              >
                <Input.TextArea rows={3} />
              </Form.Item>
              <Form.Item
                label="安全提示（每行一条）"
                name="safety_notes"
                rules={[{ required: true }]}
              >
                <Input.TextArea rows={2} />
              </Form.Item>
              <Form.Item
                label="观察指标（每行一条，1–4 条）"
                name="observation_indicators"
                rules={[{ required: true }]}
              >
                <Input.TextArea rows={2} />
              </Form.Item>
              <Form.Item
                label="家庭延伸任务（≤200 字）"
                name="home_extension"
                rules={[{ required: true }]}
              >
                <Input.TextArea rows={2} maxLength={200} showCount />
              </Form.Item>
              <Space wrap>
                <Button type="primary" htmlType="submit" loading={saving}>
                  保存草稿并重新审核
                </Button>
              </Space>
            </Form>
          ) : content ? (
            <ReadonlyContent content={content} />
          ) : (
            <Typography.Text type="secondary">暂无版本内容</Typography.Text>
          )}

          {isDraft ? (
            <>
              <div style={{ marginTop: 16 }}>
                {warnings.length > 0 ? (
                  <Checkbox
                    checked={warningsAcknowledged}
                    onChange={(event) =>
                      setWarningsAcknowledged(event.target.checked)
                    }
                  >
                    我已阅读并确认以上安全警告（warnings_acknowledged）
                  </Checkbox>
                ) : null}
              </div>
              <Space wrap style={{ marginTop: 16 }}>
                <Button
                  type="primary"
                  loading={approving}
                  onClick={() => void handleApprove()}
                >
                  确认活动（approved）
                </Button>
                <Popconfirm
                  title="确认归档该草稿活动？"
                  onConfirm={() => void handleArchive()}
                  okText="归档"
                  cancelText="取消"
                >
                  <Button danger loading={archiving}>
                    归档
                  </Button>
                </Popconfirm>
              </Space>
            </>
          ) : activity.status === "approved" ? (
            <Space wrap style={{ marginTop: 16 }}>
              <Alert
                type="success"
                showIcon
                message="活动已确认，不可编辑；如需修改请新建活动/新版本（P0 为新建活动）。"
              />
              <Popconfirm
                title="确认归档该已确认活动？归档后不可再编辑或确认。"
                onConfirm={() => void handleArchive()}
                okText="归档"
                cancelText="取消"
              >
                <Button danger loading={archiving}>
                  归档活动
                </Button>
              </Popconfirm>
            </Space>
          ) : (
            <Alert
              type="info"
              showIcon
              message="活动已归档，只读展示。"
              style={{ marginTop: 16 }}
            />
          )}
        </Card>

        <Card title="家长任务（匿名链接）" className="page-card">
          {activity.status === "approved" ? (
            <Space direction="vertical" size="middle" style={{ width: "100%" }}>
              <Button
                type="primary"
                loading={creatingTask}
                onClick={() => void handleCreateTask()}
              >
                生成家长任务
              </Button>
              {createdLink ? (
                <Alert
                  type="warning"
                  showIcon
                  message="家长任务链接（仅显示一次，请立即复制）"
                  description={
                    <Space direction="vertical" size={6}>
                      <Typography.Text copyable={{ text: fullLink }}>
                        {fullLink}
                      </Typography.Text>
                      <Typography.Text className="muted-text">
                        过期时间：{new Date(createdLink.expires_at).toLocaleString()}
                      </Typography.Text>
                    </Space>
                  }
                />
              ) : null}
            </Space>
          ) : (
            <Alert
              type="info"
              showIcon
              message="仅已确认（approved）活动可生成家长任务。"
            />
          )}
          <div style={{ marginTop: 16 }}>
            <Table<ParentTask>
              rowKey="id"
              size="small"
              columns={taskColumns}
              dataSource={tasks}
              pagination={{ pageSize: 10, showSizeChanger: false }}
              locale={{ emptyText: "暂无家长任务" }}
            />
          </div>
        </Card>
      </div>
    </div>
  );
}
