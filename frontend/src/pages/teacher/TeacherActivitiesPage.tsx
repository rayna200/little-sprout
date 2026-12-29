import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Alert,
  Button,
  Card,
  Col,
  Divider,
  Form,
  Input,
  InputNumber,
  Row,
  Select,
  Space,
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
  STATUS_LABELS,
  THEMES_BY_AGE_BAND,
} from "../../constants";
import type {
  ActivitySummary,
  Candidate,
  ClassOut,
  GenerateMeta,
} from "../../api/types";

interface GenerateFormValues {
  class_id: string;
  theme: string;
  materials: string;
  duration_minutes?: number | null;
  notes?: string;
}

const STATUS_COLORS: Record<string, string> = {
  draft: "gold",
  approved: "green",
  archived: "default",
};

function splitMaterials(value: string): string[] {
  return value
    .split(/[,，\n]/)
    .map((item) => item.trim())
    .filter(Boolean);
}

export default function TeacherActivitiesPage() {
  const navigate = useNavigate();
  const [form] = Form.useForm<GenerateFormValues>();
  const [classes, setClasses] = useState<ClassOut[]>([]);
  const [selectedClassId, setSelectedClassId] = useState("");
  const [activities, setActivities] = useState<ActivitySummary[]>([]);
  const [initialLoading, setInitialLoading] = useState(true);
  const [loadingActivities, setLoadingActivities] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [savingIndex, setSavingIndex] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [candidates, setCandidates] = useState<Candidate[]>([]);
  const [meta, setMeta] = useState<GenerateMeta | null>(null);
  const [generatedTheme, setGeneratedTheme] = useState("");
  const [generatedClassId, setGeneratedClassId] = useState("");

  const selectedClass = classes.find((item) => item.id === selectedClassId);
  const availableThemes = THEMES_BY_AGE_BAND[selectedClass?.age_band ?? "4-5"] ?? [];

  const loadActivities = useCallback(async (classId?: string) => {
    const target = classId ?? selectedClassId;
    if (!target) return;
    setLoadingActivities(true);
    try {
      const response = await api.listActivities({ class_id: target, page_size: 100 });
      setActivities(response.items);
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setLoadingActivities(false);
    }
  }, [selectedClassId]);

  useEffect(() => {
    let cancelled = false;
    const init = async () => {
      setInitialLoading(true);
      try {
        const response = await api.listClasses();
        if (cancelled) return;
        setClasses(response.classes);
        const first = response.classes[0];
        if (first) {
          setSelectedClassId(first.id);
          const themes = THEMES_BY_AGE_BAND[first.age_band] ?? [];
          form.setFieldsValue({ class_id: first.id, theme: themes[0] });
          const activityRes = await api.listActivities({
            class_id: first.id,
            page_size: 100,
          });
          if (!cancelled) setActivities(activityRes.items);
        }
      } catch (err) {
        if (!cancelled) setError(formatApiError(err));
      } finally {
        if (!cancelled) setInitialLoading(false);
      }
    };
    void init();
    return () => {
      cancelled = true;
    };
  }, [form]);

  const handleClassChange = (classId: string) => {
    setSelectedClassId(classId);
    const cls = classes.find((item) => item.id === classId);
    const themes = THEMES_BY_AGE_BAND[cls?.age_band ?? "4-5"] ?? [];
    form.setFieldsValue({ class_id: classId, theme: themes[0] });
    setCandidates([]);
    setMeta(null);
    void loadActivities(classId);
  };

  const handleGenerate = async (values: GenerateFormValues) => {
    const materials = splitMaterials(values.materials ?? "");
    if (materials.length === 0) {
      setError("请至少填写一种可用材料（用逗号分隔）。");
      return;
    }
    setGenerating(true);
    setError(null);
    try {
      const response = await api.generateActivity({
        class_id: values.class_id,
        theme: values.theme,
        materials,
        duration_minutes:
          typeof values.duration_minutes === "number"
            ? values.duration_minutes
            : undefined,
        notes: values.notes?.trim() ? values.notes.trim() : undefined,
      });
      setCandidates(response.candidates);
      setMeta(response.meta);
      setGeneratedTheme(values.theme);
      setGeneratedClassId(values.class_id);
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setGenerating(false);
    }
  };

  const handleSave = async (index: number) => {
    const candidate = candidates[index];
    if (!candidate || !generatedClassId) return;
    setSavingIndex(index);
    setError(null);
    try {
      const detail = await api.saveActivity({
        class_id: generatedClassId,
        theme: generatedTheme,
        candidate,
      });
      message.success("已保存为草稿");
      navigate(`/teacher/activities/${detail.id}`);
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setSavingIndex(null);
    }
  };

  const columns: TableColumnsType<ActivitySummary> = [
    {
      title: "活动标题",
      dataIndex: "title",
      key: "title",
      render: (title: string, record) => (
        <Button
          type="link"
          style={{ padding: 0 }}
          onClick={() => navigate(`/teacher/activities/${record.id}`)}
        >
          {title}
        </Button>
      ),
    },
    { title: "主题", dataIndex: "theme", key: "theme" },
    {
      title: "年龄段",
      dataIndex: "age_band",
      key: "age_band",
      render: (value: string) => AGE_BAND_LABELS[value] ?? value,
    },
    {
      title: "状态",
      dataIndex: "status",
      key: "status",
      render: (value: string) => (
        <Tag color={STATUS_COLORS[value] ?? "default"}>
          {STATUS_LABELS[value] ?? value}
        </Tag>
      ),
    },
    {
      title: "更新时间",
      dataIndex: "updated_at",
      key: "updated_at",
      render: (value: string) => (value ? new Date(value).toLocaleString() : "-"),
    },
    {
      title: "操作",
      key: "actions",
      render: (_, record) => (
        <Button
          size="small"
          onClick={() => navigate(`/teacher/activities/${record.id}`)}
        >
          查看/审核
        </Button>
      ),
    },
  ];

  return (
    <div>
      <AppHeader
        title="教师工作台 · 活动"
        extra={
          <Space wrap>
            <Button onClick={() => navigate("/teacher/activities")}>活动列表</Button>
            {selectedClassId ? (
              <Button
                onClick={() => navigate(`/teacher/classes/${selectedClassId}`)}
              >
                班级匿名汇总
              </Button>
            ) : null}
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

        <Card
          title="生成 3 个候选活动"
          className="page-card"
          loading={initialLoading}
        >
          <Form<GenerateFormValues>
            form={form}
            layout="vertical"
            onFinish={handleGenerate}
            initialValues={{ duration_minutes: 12 }}
          >
            <Row gutter={16}>
              <Col xs={24} md={12} lg={8}>
                <Form.Item
                  label="班级（年龄段来自班级）"
                  name="class_id"
                  rules={[{ required: true, message: "请选择班级" }]}
                >
                  <Select
                    onChange={handleClassChange}
                    options={classes.map((cls) => ({
                      value: cls.id,
                      label: `${cls.name}（${AGE_BAND_LABELS[cls.age_band] ?? cls.age_band}）`,
                    }))}
                  />
                </Form.Item>
              </Col>
              <Col xs={24} md={12} lg={8}>
                <Form.Item
                  label="主题"
                  name="theme"
                  rules={[{ required: true, message: "请选择主题" }]}
                >
                  <Select
                    options={availableThemes.map((theme) => ({
                      value: theme,
                      label: theme,
                    }))}
                  />
                </Form.Item>
              </Col>
              <Col xs={24} md={12} lg={4}>
                <Form.Item label="时长（分钟）" name="duration_minutes">
                  <InputNumber min={5} max={30} style={{ width: "100%" }} />
                </Form.Item>
              </Col>
              <Col xs={24} md={12} lg={4}>
                <Form.Item label="材料">
                  <Button
                    type="primary"
                    htmlType="submit"
                    loading={generating}
                    block
                  >
                    {generating ? "生成中…" : "生成候选"}
                  </Button>
                </Form.Item>
              </Col>
            </Row>
            <Row gutter={16}>
              <Col xs={24} md={12}>
                <Form.Item
                  label="可用材料（逗号分隔）"
                  name="materials"
                  rules={[{ required: true, message: "请填写可用材料" }]}
                >
                  <Input placeholder="例如：透明水盆，清水，大块塑料积木" />
                </Form.Item>
              </Col>
              <Col xs={24} md={12}>
                <Form.Item label="备注（可选，≤500 字）" name="notes">
                  <Input.TextArea
                    rows={2}
                    maxLength={500}
                    showCount
                    placeholder="例如：班里人数较多，可在室内进行"
                  />
                </Form.Item>
              </Col>
            </Row>
          </Form>
          {meta ? (
            <Typography.Text type="secondary" className="muted-text">
              本结果由 {meta.provider} / {meta.model} 生成（prompt{" "}
              {meta.prompt_version}，耗时 {meta.latency_ms} ms，修复重试{" "}
              {meta.repair_count} 次{meta.mock ? "，mock 模式" : ""}）。
            </Typography.Text>
          ) : null}
        </Card>

        {candidates.length > 0 ? (
          <Card title="候选活动（AI 生成，需教师审核）" className="page-card">
            <Row gutter={[16, 16]}>
              {candidates.map((candidate, index) => {
                const review = candidate.safety_review;
                const blocked = review.status === "blocked";
                return (
                  <Col xs={24} lg={8} key={`${candidate.title}-${index}`}>
                    <Card
                      size="small"
                      title={candidate.title}
                      extra={
                        <Tag color={blocked ? "red" : "green"}>
                          {blocked ? "安全阻断" : "审核通过"}
                        </Tag>
                      }
                      actions={[
                        <Button
                          key="save"
                          type="primary"
                          disabled={blocked}
                          loading={savingIndex === index}
                          onClick={() => void handleSave(index)}
                        >
                          {blocked ? "不可保存（安全阻断）" : "保存为草稿"}
                        </Button>,
                      ]}
                    >
                      <Space direction="vertical" size={6} style={{ width: "100%" }}>
                        <Typography.Text type="secondary">
                          {AGE_BAND_LABELS[candidate.age_band]} ·{" "}
                          {candidate.domain} · {candidate.duration_minutes} 分钟 ·
                          成人陪同：{candidate.requires_adult ? "是" : "否"}
                        </Typography.Text>
                        {review.blocked_rules.length > 0 ? (
                          <Alert
                            type="error"
                            showIcon
                            message="命中硬阻断规则"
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
                        {review.warnings.length > 0 ? (
                          <Alert
                            type="warning"
                            showIcon
                            message="需要教师确认的警告"
                            description={
                              <ul className="list-compact">
                                {review.warnings.map((rule) => (
                                  <li key={rule.rule_id}>
                                    {rule.rule_id}：{rule.message}
                                  </li>
                                ))}
                              </ul>
                            }
                          />
                        ) : null}
                        <div>
                          <Typography.Text strong>材料：</Typography.Text>{" "}
                          {candidate.materials.map((item) => (
                            <Tag key={item}>{item}</Tag>
                          ))}
                        </div>
                        <div>
                          <Typography.Text strong>步骤：</Typography.Text>
                          <ol className="list-compact">
                            {candidate.steps.map((step, stepIndex) => (
                              <li key={`${step}-${stepIndex}`}>{step}</li>
                            ))}
                          </ol>
                        </div>
                        <div>
                          <Typography.Text strong>安全提示：</Typography.Text>
                          <ul className="list-compact">
                            {candidate.safety_notes.map((note, noteIndex) => (
                              <li key={`${note}-${noteIndex}`}>{note}</li>
                            ))}
                          </ul>
                        </div>
                        <div>
                          <Typography.Text strong>观察指标：</Typography.Text>
                          <ul className="list-compact">
                            {candidate.observation_indicators.map((item, idx) => (
                              <li key={`${item}-${idx}`}>{item}</li>
                            ))}
                          </ul>
                        </div>
                        <Typography.Paragraph style={{ marginBottom: 0 }}>
                          <Typography.Text strong>家庭延伸：</Typography.Text>
                          {candidate.home_extension}
                        </Typography.Paragraph>
                        <Typography.Text type="secondary" className="muted-text">
                          来源：{candidate.sources.join("、")}；规则版本：
                          {review.engine_version}
                        </Typography.Text>
                      </Space>
                    </Card>
                  </Col>
                );
              })}
            </Row>
          </Card>
        ) : null}

        <Divider />
        <Card
          title={`本班活动${selectedClass ? `（${selectedClass.name}）` : ""}`}
          extra={
            <Button
              size="small"
              loading={loadingActivities}
              onClick={() => void loadActivities()}
            >
              刷新
            </Button>
          }
          className="page-card"
        >
          <Table<ActivitySummary>
            rowKey="id"
            size="small"
            loading={loadingActivities}
            columns={columns}
            dataSource={activities}
            pagination={{ pageSize: 10, showSizeChanger: false }}
            locale={{ emptyText: "暂无活动，请先生成并保存候选活动" }}
          />
        </Card>
      </div>
    </div>
  );
}
