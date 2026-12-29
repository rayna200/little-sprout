import { useCallback, useEffect, useState } from "react";
import type { ChangeEvent } from "react";
import { useNavigate } from "react-router-dom";
import {
  Alert,
  Button,
  Card,
  Checkbox,
  Col,
  Form,
  Input,
  Modal,
  Popconfirm,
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
import { AGE_BAND_LABELS } from "../../constants";
import type {
  ResourceCategory,
  ResourceExportPayload,
  ResourceItem,
  ResourcePayload,
  ResourceStatus,
} from "../../api/types";

const CATEGORY_LABELS: Record<ResourceCategory, string> = {
  guideline_excerpt: "指南摘录",
  activity_template: "活动模板",
  reference: "参考资料",
};

const STATUS_LABELS: Record<ResourceStatus, string> = {
  draft: "草稿",
  reviewed: "已审核",
  archived: "已归档",
};

const STATUS_COLORS: Record<ResourceStatus, string> = {
  draft: "gold",
  reviewed: "green",
  archived: "default",
};

const CATEGORY_OPTIONS = (
  Object.keys(CATEGORY_LABELS) as ResourceCategory[]
).map((value) => ({ value, label: CATEGORY_LABELS[value] }));

const AGE_BAND_OPTIONS = Object.entries(AGE_BAND_LABELS).map(
  ([value, label]) => ({ value, label }),
);

const READONLY_NOTICE =
  "受保护只读范围：安全规则（safety_rules.yaml）、审计日志、已确认活动、家长反馈与 content/ 生成内容均不可在此编辑，仅只读展示。本资源库仅用于管理端存储（不接入生成检索，不修改 content/）。";

interface ResourceFormValues {
  category: ResourceCategory;
  title: string;
  summary?: string;
  body?: string;
  url?: string;
  age_band?: string;
  theme?: string;
  tags?: string;
  source_note?: string;
}

function splitTags(value: string | undefined): string[] {
  return (value ?? "")
    .split(/[,，]/)
    .map((item) => item.trim())
    .filter(Boolean);
}

export default function AdminResourcesPage() {
  const navigate = useNavigate();
  const [form] = Form.useForm<ResourceFormValues>();
  const [items, setItems] = useState<ResourceItem[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const pageSize = 20;
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [q, setQ] = useState("");
  const [category, setCategory] = useState("");
  const [ageBand, setAgeBand] = useState("");
  const [theme, setTheme] = useState("");
  const [status, setStatus] = useState("");
  const [includeArchived, setIncludeArchived] = useState(false);
  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<ResourceItem | null>(null);
  const [viewOnly, setViewOnly] = useState(false);
  const [modalError, setModalError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [importing, setImporting] = useState(false);
  const [importText, setImportText] = useState("");

  const buildFilters = useCallback(
    () => ({
      q: q.trim() || undefined,
      category: category || undefined,
      age_band: ageBand || undefined,
      theme: theme.trim() || undefined,
      status: status || undefined,
      include_archived: includeArchived || undefined,
    }),
    [q, category, ageBand, theme, status, includeArchived],
  );

  const load = useCallback(
    async (targetPage: number, filters?: Record<string, unknown>) => {
      setLoading(true);
      setError(null);
      try {
        const response = await api.listAdminResources({
          ...(filters ?? {}),
          page: targetPage,
          page_size: pageSize,
        });
        setItems(response.items);
        setTotal(response.total);
        setPage(response.page);
      } catch (err) {
        setError(formatApiError(err));
      } finally {
        setLoading(false);
      }
    },
    [],
  );

  useEffect(() => {
    void load(1);
  }, [load]);

  const reloadCurrent = useCallback(
    (targetPage?: number) => {
      void load(targetPage ?? page, buildFilters());
    },
    [buildFilters, load, page],
  );

  const handleSearch = () => {
    void load(1, buildFilters());
  };

  const handleReset = () => {
    setQ("");
    setCategory("");
    setAgeBand("");
    setTheme("");
    setStatus("");
    setIncludeArchived(false);
    void load(1, {});
  };

  const fillForm = (record: ResourceItem) => {
    form.setFieldsValue({
      category: record.category,
      title: record.title,
      summary: record.summary ?? "",
      body: record.body ?? "",
      url: record.url ?? "",
      age_band: record.age_band ?? undefined,
      theme: record.theme ?? "",
      tags: record.tags.join("，"),
      source_note: record.source_note ?? "",
    });
  };

  const openCreate = () => {
    setEditing(null);
    setViewOnly(false);
    setModalError(null);
    form.resetFields();
    form.setFieldsValue({
      category: "guideline_excerpt",
      title: "",
      summary: "",
      body: "",
      url: "",
      theme: "",
      tags: "",
      source_note: "",
    });
    setModalOpen(true);
  };

  const openEdit = (record: ResourceItem) => {
    setEditing(record);
    setViewOnly(false);
    setModalError(null);
    form.resetFields();
    fillForm(record);
    setModalOpen(true);
  };

  const openView = (record: ResourceItem) => {
    setEditing(record);
    setViewOnly(true);
    setModalError(null);
    form.resetFields();
    fillForm(record);
    setModalOpen(true);
  };

  const closeModal = () => {
    if (saving) return;
    setModalOpen(false);
    setEditing(null);
    setViewOnly(false);
    setModalError(null);
  };

  const handleSubmit = async (values: ResourceFormValues) => {
    setSaving(true);
    setModalError(null);
    try {
      const payload: ResourcePayload = {
        category: values.category,
        title: values.title.trim(),
        summary: values.summary?.trim() ? values.summary.trim() : null,
        body: values.body?.trim() ? values.body : null,
        url: values.url?.trim() ? values.url.trim() : null,
        age_band: (values.age_band as ResourcePayload["age_band"]) ?? null,
        theme: values.theme?.trim() ? values.theme.trim() : null,
        tags: splitTags(values.tags),
        source_note: values.source_note?.trim() ? values.source_note.trim() : null,
      };
      if (editing) {
        await api.updateAdminResource(editing.id, payload);
        message.success(
          editing.status === "reviewed"
            ? "已保存，资源重置为草稿并递增版本号，请重新审核"
            : "资源已保存，版本号已递增并重置为草稿",
        );
      } else {
        await api.createAdminResource(payload);
        message.success("资源草稿已创建");
      }
      setModalOpen(false);
      setEditing(null);
      reloadCurrent(1);
    } catch (err) {
      setModalError(formatApiError(err));
    } finally {
      setSaving(false);
    }
  };

  const handleReview = async (record: ResourceItem) => {
    setError(null);
    try {
      await api.reviewAdminResource(record.id);
      message.success("资源已审核通过");
      reloadCurrent();
    } catch (err) {
      setError(formatApiError(err));
    }
  };

  const handleArchive = async (record: ResourceItem) => {
    setError(null);
    try {
      await api.archiveAdminResource(record.id);
      message.success("资源已归档");
      reloadCurrent();
    } catch (err) {
      setError(formatApiError(err));
    }
  };

  const handleExport = async () => {
    setExporting(true);
    setError(null);
    try {
      const data = await api.exportAdminResources(includeArchived);
      const blob = new Blob([JSON.stringify(data, null, 2)], {
        type: "application/json",
      });
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = "resources-export.json";
      document.body.appendChild(anchor);
      anchor.click();
      anchor.remove();
      URL.revokeObjectURL(url);
      message.success("已导出资源 JSON");
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setExporting(false);
    }
  };

  const runImport = async (raw: unknown) => {
    if (
      !raw ||
      typeof raw !== "object" ||
      !("format_version" in raw) ||
      !("resources" in raw) ||
      !Array.isArray((raw as { resources?: unknown }).resources)
    ) {
      setError("导入 JSON 必须包含 format_version=1 与 resources 数组");
      return;
    }
    const payload = raw as ResourceExportPayload;
    if (payload.format_version !== 1) {
      setError("导入 JSON 的 format_version 必须为 1");
      return;
    }
    setImporting(true);
    setError(null);
    try {
      const response = await api.importAdminResources(payload);
      message.success(`已导入 ${response.imported} 条资源（草稿 v1）`);
      setImportText("");
      reloadCurrent(1);
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setImporting(false);
    }
  };

  const handleFileChange = async (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    try {
      const text = await file.text();
      const parsed: unknown = JSON.parse(text);
      await runImport(parsed);
    } catch {
      setError("无法解析导入文件，请选择合法 JSON 文件");
    }
  };

  const handlePasteImport = async () => {
    try {
      const parsed: unknown = JSON.parse(importText);
      await runImport(parsed);
    } catch {
      setError("粘贴内容不是合法 JSON");
    }
  };

  const columns: TableColumnsType<ResourceItem> = [
    {
      title: "标题",
      dataIndex: "title",
      key: "title",
      render: (value: string, record) => (
        <Button
          type="link"
          style={{ padding: 0, textAlign: "left", whiteSpace: "normal" }}
          onClick={() => openView(record)}
        >
          {value}
        </Button>
      ),
    },
    {
      title: "类别",
      dataIndex: "category",
      key: "category",
      render: (value: ResourceCategory) => (
        <Tag>{CATEGORY_LABELS[value] ?? value}</Tag>
      ),
    },
    {
      title: "状态",
      dataIndex: "status",
      key: "status",
      render: (value: ResourceStatus) => (
        <Tag color={STATUS_COLORS[value] ?? "default"}>
          {STATUS_LABELS[value] ?? value}
        </Tag>
      ),
    },
    { title: "版本", dataIndex: "version", key: "version", width: 70 },
    {
      title: "年龄段",
      dataIndex: "age_band",
      key: "age_band",
      render: (value: string | null) =>
        value ? AGE_BAND_LABELS[value] ?? value : "-",
    },
    {
      title: "主题",
      dataIndex: "theme",
      key: "theme",
      render: (value: string | null) => value || "-",
    },
    {
      title: "更新时间",
      dataIndex: "updated_at",
      key: "updated_at",
      render: (value: string) =>
        value ? new Date(value).toLocaleString() : "-",
    },
    {
      title: "操作",
      key: "actions",
      render: (_, record) => (
        <Space wrap size="small">
          {record.status === "archived" ? (
            <Button size="small" onClick={() => openView(record)}>
              查看
            </Button>
          ) : (
            <Button size="small" onClick={() => openEdit(record)}>
              编辑
            </Button>
          )}
          {record.status === "draft" ? (
            <Button
              size="small"
              type="primary"
              onClick={() => void handleReview(record)}
            >
              审核
            </Button>
          ) : null}
          {record.status !== "archived" ? (
            <Popconfirm
              title="确认归档该资源？归档后不可编辑或审核。"
              okText="归档"
              cancelText="取消"
              onConfirm={() => void handleArchive(record)}
            >
              <Button size="small" danger>
                归档
              </Button>
            </Popconfirm>
          ) : null}
        </Space>
      ),
    },
  ];

  return (
    <div>
      <AppHeader
        title="资源库管理"
        extra={
          <Button onClick={() => navigate("/admin")}>返回运营页</Button>
        }
      />
      <div className="page-container">
        <Alert
          type="info"
          showIcon
          message={READONLY_NOTICE}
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
          title="资源库"
          className="page-card"
          extra={
            <Space wrap>
              <Button type="primary" onClick={openCreate}>
                新建资源
              </Button>
              <Button loading={exporting} onClick={() => void handleExport()}>
                导出 JSON
              </Button>
            </Space>
          }
        >
          <Space direction="vertical" size="middle" style={{ width: "100%" }}>
            <Row gutter={[12, 12]}>
              <Col xs={24} md={12} lg={6}>
                <Input
                  placeholder="搜索标题/正文/标签"
                  value={q}
                  onChange={(event) => setQ(event.target.value)}
                  onPressEnter={handleSearch}
                  allowClear
                />
              </Col>
              <Col xs={12} md={6} lg={4}>
                <Select
                  placeholder="类别"
                  style={{ width: "100%" }}
                  value={category || undefined}
                  allowClear
                  options={CATEGORY_OPTIONS}
                  onChange={(value) => setCategory(value ?? "")}
                />
              </Col>
              <Col xs={12} md={6} lg={4}>
                <Select
                  placeholder="年龄段"
                  style={{ width: "100%" }}
                  value={ageBand || undefined}
                  allowClear
                  options={AGE_BAND_OPTIONS}
                  onChange={(value) => setAgeBand(value ?? "")}
                />
              </Col>
              <Col xs={12} md={6} lg={4}>
                <Input
                  placeholder="主题"
                  value={theme}
                  onChange={(event) => setTheme(event.target.value)}
                  onPressEnter={handleSearch}
                  allowClear
                />
              </Col>
              <Col xs={12} md={6} lg={3}>
                <Select
                  placeholder="状态"
                  style={{ width: "100%" }}
                  value={status || undefined}
                  allowClear
                  options={[
                    { value: "draft", label: "草稿" },
                    { value: "reviewed", label: "已审核" },
                    { value: "archived", label: "已归档" },
                  ]}
                  onChange={(value) => setStatus(value ?? "")}
                />
              </Col>
              <Col xs={24} md={12} lg={3}>
                <Space wrap>
                  <Checkbox
                    checked={includeArchived}
                    onChange={(event) =>
                      setIncludeArchived(event.target.checked)
                    }
                  >
                    含归档
                  </Checkbox>
                </Space>
              </Col>
            </Row>
            <Space wrap>
              <Button type="primary" onClick={handleSearch}>
                查询
              </Button>
              <Button onClick={handleReset}>重置</Button>
              <Typography.Text type="secondary" className="muted-text">
                共 {total} 条资源
              </Typography.Text>
            </Space>
            <Table<ResourceItem>
              rowKey="id"
              size="small"
              loading={loading}
              columns={columns}
              dataSource={items}
              pagination={{
                current: page,
                pageSize,
                total,
                showSizeChanger: false,
                onChange: (nextPage) => {
                  void load(nextPage, buildFilters());
                },
              }}
              locale={{ emptyText: "暂无资源，点击“新建资源”创建草稿" }}
            />
          </Space>
        </Card>

        <Card title="导入资源 JSON" className="page-card">
          <Space direction="vertical" size="middle" style={{ width: "100%" }}>
            <Typography.Text type="secondary">
              支持选择导出的 JSON 文件，或粘贴导出 JSON 后导入；导入项统一创建为新草稿（version=1），不覆盖现有资源。
            </Typography.Text>
            <Space wrap>
              <input
                type="file"
                accept="application/json,.json"
                onChange={(event) => void handleFileChange(event)}
                disabled={importing}
              />
              <Button
                type="primary"
                loading={importing}
                disabled={!importText.trim()}
                onClick={() => void handlePasteImport()}
              >
                导入粘贴 JSON
              </Button>
            </Space>
            <Input.TextArea
              rows={4}
              value={importText}
              onChange={(event) => setImportText(event.target.value)}
              placeholder='{"format_version": 1, "resources": [...]}'
            />
          </Space>
        </Card>

        <Modal
          open={modalOpen}
          title={
            viewOnly
              ? "查看资源（只读）"
              : editing
                ? "编辑资源（保存后重置为草稿并递增版本号）"
                : "新建资源"
          }
          width={760}
          onCancel={closeModal}
          destroyOnClose
          footer={
            viewOnly ? (
              <Button onClick={closeModal}>关闭</Button>
            ) : (
              <Space>
                <Button onClick={closeModal} disabled={saving}>
                  取消
                </Button>
                <Button
                  type="primary"
                  loading={saving}
                  onClick={() => form.submit()}
                >
                  保存
                </Button>
              </Space>
            )
          }
        >
          {modalError ? (
            <Alert
              type="error"
              showIcon
              message={modalError}
              style={{ marginBottom: 12 }}
            />
          ) : null}
          {editing && editing.status === "reviewed" && !viewOnly ? (
            <Alert
              type="warning"
              showIcon
              message="该资源已审核；保存修改后将重置为草稿（draft）并递增版本号，需要重新审核。"
              style={{ marginBottom: 12 }}
            />
          ) : null}
          <Form<ResourceFormValues>
            form={form}
            layout="vertical"
            disabled={viewOnly}
            onFinish={(values) => void handleSubmit(values)}
          >
            <Form.Item
              label="类别"
              name="category"
              rules={[{ required: true, message: "请选择资源类别" }]}
            >
              <Select options={CATEGORY_OPTIONS} />
            </Form.Item>
            <Form.Item
              label="标题（1–200 字）"
              name="title"
              rules={[{ required: true, message: "请输入标题" }]}
            >
              <Input maxLength={200} showCount />
            </Form.Item>
            <Form.Item label="摘要（≤500 字）" name="summary">
              <Input.TextArea rows={2} maxLength={500} showCount />
            </Form.Item>
            <Form.Item
              label="正文（指南摘录/活动模板必填；参考资料与链接至少一项；≤5000 字）"
              name="body"
            >
              <Input.TextArea rows={6} maxLength={5000} showCount />
            </Form.Item>
            <Form.Item
              label="链接 URL（可选，http/https；参考资料链接必填或填正文）"
              name="url"
            >
              <Input maxLength={500} placeholder="https://..." />
            </Form.Item>
            <Row gutter={16}>
              <Col xs={24} md={8}>
                <Form.Item label="年龄段（可选）" name="age_band">
                  <Select allowClear options={AGE_BAND_OPTIONS} />
                </Form.Item>
              </Col>
              <Col xs={24} md={8}>
                <Form.Item label="主题（可选，≤50 字）" name="theme">
                  <Input maxLength={50} />
                </Form.Item>
              </Col>
              <Col xs={24} md={8}>
                <Form.Item label="标签（逗号分隔，≤20 项）" name="tags">
                  <Input placeholder="例如：指南，科学" />
                </Form.Item>
              </Col>
            </Row>
            <Form.Item label="来源/版权说明（≤500 字）" name="source_note">
              <Input.TextArea rows={2} maxLength={500} showCount />
            </Form.Item>
          </Form>
        </Modal>
      </div>
    </div>
  );
}
