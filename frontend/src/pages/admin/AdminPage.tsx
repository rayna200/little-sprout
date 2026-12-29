import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Alert,
  Button,
  Card,
  Col,
  Descriptions,
  Input,
  Pagination,
  Row,
  Space,
  Table,
  Tabs,
  Tag,
  Typography,
} from "antd";
import type { TableColumnsType } from "antd";
import { AppHeader } from "../../components/AppHeader";
import { api } from "../../api/endpoints";
import { formatApiError } from "../../api/client";
import { AGE_BAND_LABELS } from "../../constants";
import type {
  AdminOverview,
  AuditLogItem,
  AuditLogListResponse,
  ContentSources,
  EvalReport,
  GuidelineSource,
  RecentSafetyBlock,
  RuleSummary,
  SafetyRulesSummary,
  TemplateSource,
} from "../../api/types";

export default function AdminPage() {
  const navigate = useNavigate();
  const [overview, setOverview] = useState<AdminOverview | null>(null);
  const [rules, setRules] = useState<SafetyRulesSummary | null>(null);
  const [sources, setSources] = useState<ContentSources | null>(null);
  const [evalReports, setEvalReports] = useState<EvalReport[]>([]);
  const [audit, setAudit] = useState<AuditLogListResponse | null>(null);
  const [actionFilter, setActionFilter] = useState("");
  const [resourceFilter, setResourceFilter] = useState("");
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [auditLoading, setAuditLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadAudit = useCallback(
    async (targetPage: number, action?: string, resourceType?: string) => {
      setAuditLoading(true);
      try {
        const response = await api.adminAuditLogs({
          action: action ?? undefined,
          resource_type: resourceType ?? undefined,
          page: targetPage,
          page_size: 20,
        });
        setAudit(response);
        setPage(response.page);
      } catch (err) {
        setError(formatApiError(err));
      } finally {
        setAuditLoading(false);
      }
    },
    [],
  );

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      setLoading(true);
      try {
        const [overviewRes, rulesRes, sourcesRes, evalRes, auditRes] =
          await Promise.all([
            api.adminOverview(),
            api.adminSafetyRules(),
            api.adminContentSources(),
            api.adminEvalRuns(),
            api.adminAuditLogs({ page: 1, page_size: 20 }),
          ]);
        if (cancelled) return;
        setOverview(overviewRes);
        setRules(rulesRes);
        setSources(sourcesRes);
        setEvalReports(evalRes.reports);
        setAudit(auditRes);
      } catch (err) {
        if (!cancelled) setError(formatApiError(err));
      } finally {
        if (!cancelled) setLoading(false);
      }
    };
    void load();
    return () => {
      cancelled = true;
    };
  }, []);

  const blockColumns: TableColumnsType<RecentSafetyBlock> = [
    {
      title: "时间",
      dataIndex: "created_at",
      key: "created_at",
      render: (value: string) => (value ? new Date(value).toLocaleString() : "-"),
    },
    { title: "资源类型", dataIndex: "resource_type", key: "resource_type" },
    {
      title: "资源 ID",
      dataIndex: "resource_id",
      key: "resource_id",
      render: (value: string | null) => value ?? "-",
    },
    {
      title: "摘要",
      dataIndex: "metadata",
      key: "metadata",
      render: (value: Record<string, unknown>) => (
        <Typography.Text code style={{ whiteSpace: "pre-wrap" }}>
          {JSON.stringify(value)}
        </Typography.Text>
      ),
    },
  ];

  const auditColumns: TableColumnsType<AuditLogItem> = [
    {
      title: "时间",
      dataIndex: "created_at",
      key: "created_at",
      render: (value: string) => (value ? new Date(value).toLocaleString() : "-"),
    },
    { title: "动作", dataIndex: "action", key: "action" },
    { title: "资源类型", dataIndex: "resource_type", key: "resource_type" },
    {
      title: "操作者",
      dataIndex: "actor_id",
      key: "actor_id",
      render: (value: string | null) => value ?? "匿名/系统",
    },
    {
      title: "摘要",
      dataIndex: "metadata",
      key: "metadata",
      render: (value: Record<string, unknown>) => (
        <Typography.Text code style={{ whiteSpace: "pre-wrap" }}>
          {JSON.stringify(value)}
        </Typography.Text>
      ),
    },
  ];

  const ruleColumns: TableColumnsType<RuleSummary> = [
    { title: "规则 ID", dataIndex: "id", key: "id", width: 100 },
    { title: "名称", dataIndex: "name", key: "name", width: 180 },
    { title: "说明", dataIndex: "message", key: "message" },
  ];

  const templateColumns: TableColumnsType<TemplateSource> = [
    { title: "来源 ID", dataIndex: "source_id", key: "source_id" },
    { title: "标题", dataIndex: "title", key: "title" },
    { title: "主题", dataIndex: "theme", key: "theme" },
    {
      title: "年龄段",
      dataIndex: "age_band",
      key: "age_band",
      render: (value: string) => AGE_BAND_LABELS[value] ?? value,
    },
    { title: "状态", dataIndex: "status", key: "status", render: (value: string) => <Tag>{value}</Tag> },
    { title: "版本", dataIndex: "version", key: "version" },
  ];

  const guidelineColumns: TableColumnsType<GuidelineSource> = [
    { title: "来源 ID", dataIndex: "source_id", key: "source_id" },
    { title: "标题", dataIndex: "title", key: "title" },
    { title: "发布机构", dataIndex: "issuer", key: "issuer" },
    { title: "年份", dataIndex: "year", key: "year" },
    { title: "文号", dataIndex: "document_no", key: "document_no" },
    {
      title: "标签",
      dataIndex: "tags",
      key: "tags",
      render: (value: string[]) => (
        <Space wrap>
          {value.map((tag) => (
            <Tag key={tag}>{tag}</Tag>
          ))}
        </Space>
      ),
    },
    { title: "版权说明", dataIndex: "license_note", key: "license_note" },
  ];

  const evalColumns: TableColumnsType<EvalReport> = [
    { title: "报告文件", dataIndex: "name", key: "name" },
    { title: "层", dataIndex: "layer", key: "layer" },
    {
      title: "状态",
      dataIndex: "status",
      key: "status",
      render: (value: string) => (
        <Tag color={value === "passed" || value === "completed" ? "green" : value === "failed" ? "red" : "default"}>
          {value}
        </Tag>
      ),
    },
    {
      title: "汇总",
      dataIndex: "summary",
      key: "summary",
      render: (value: Record<string, unknown>) => (
        <Typography.Text code>{JSON.stringify(value)}</Typography.Text>
      ),
    },
    { title: "Provider/Model", key: "provider", render: (_, record) => `${record.provider ?? "-"} / ${record.model ?? "-"}` },
    {
      title: "用例数",
      key: "cases",
      render: (_, record) => record.cases.length,
    },
    {
      title: "开始时间",
      dataIndex: "started_at",
      key: "started_at",
      render: (value: string | null) => (value ? new Date(value).toLocaleString() : "-"),
    },
  ];

  return (
    <div>
      <AppHeader
        title="管理只读运营页"
        extra={
          <Button type="primary" onClick={() => navigate("/admin/resources")}>
            资源库管理
          </Button>
        }
      />
      <div className="page-container">
        <Alert
          type="info"
          showIcon
          message="管理端为只读展示：不能修改安全规则、硬阻断记录、活动或账号；演示内容待教研复核。"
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
        <Card loading={loading} className="page-card">
          <Tabs
            items={[
              {
                key: "overview",
                label: "运营概览",
                children: overview ? (
                  <Space direction="vertical" size="middle" style={{ width: "100%" }}>
                    <Row gutter={[12, 12]}>
                      {[
                        ["班级", overview.counts.classes],
                        ["教师", overview.counts.teachers],
                        ["活动", overview.counts.activities],
                        ["已确认活动", overview.counts.approved_activities],
                        ["家长任务", overview.counts.parent_tasks],
                        ["家长反馈", overview.counts.feedbacks],
                      ].map(([label, value]) => (
                        <Col xs={12} md={8} lg={4} key={String(label)}>
                          <Card size="small">
                            <Typography.Text type="secondary">{label}</Typography.Text>
                            <div style={{ fontSize: 22, fontWeight: 600 }}>{value}</div>
                          </Card>
                        </Col>
                      ))}
                    </Row>
                    <Typography.Title level={5} style={{ marginBottom: 0 }}>
                      最近安全阻断（最多 10 条）
                    </Typography.Title>
                    <Table<RecentSafetyBlock>
                      rowKey="id"
                      size="small"
                      columns={blockColumns}
                      dataSource={overview.recent_safety_blocks}
                      pagination={false}
                      locale={{ emptyText: "暂无安全阻断记录" }}
                    />
                  </Space>
                ) : (
                  <Typography.Text type="secondary">暂无数据</Typography.Text>
                ),
              },
              {
                key: "audit",
                label: "审计日志",
                children: (
                  <Space direction="vertical" size="middle" style={{ width: "100%" }}>
                    <Space wrap>
                      <Input
                        placeholder="按 action 过滤，如 parent_task.create"
                        value={actionFilter}
                        onChange={(event) => setActionFilter(event.target.value)}
                        style={{ width: 260 }}
                        allowClear
                      />
                      <Input
                        placeholder="按 resource_type 过滤，如 parent_task"
                        value={resourceFilter}
                        onChange={(event) => setResourceFilter(event.target.value)}
                        style={{ width: 260 }}
                        allowClear
                      />
                      <Button
                        type="primary"
                        onClick={() =>
                          void loadAudit(1, actionFilter.trim(), resourceFilter.trim())
                        }
                      >
                        查询
                      </Button>
                      <Button
                        onClick={() => {
                          setActionFilter("");
                          setResourceFilter("");
                          void loadAudit(1, "", "");
                        }}
                      >
                        重置
                      </Button>
                    </Space>
                    <Table<AuditLogItem>
                      rowKey="id"
                      size="small"
                      loading={auditLoading}
                      columns={auditColumns}
                      dataSource={audit?.items ?? []}
                      pagination={false}
                      locale={{ emptyText: "暂无审计日志" }}
                    />
                    {audit ? (
                      <Pagination
                        current={audit.page}
                        pageSize={audit.page_size}
                        total={audit.total}
                        showSizeChanger={false}
                        onChange={(nextPage) =>
                          void loadAudit(
                            nextPage,
                            actionFilter.trim(),
                            resourceFilter.trim(),
                          )
                        }
                      />
                    ) : null}
                  </Space>
                ),
              },
              {
                key: "rules",
                label: "安全规则",
                children: rules ? (
                  <Space direction="vertical" size="middle" style={{ width: "100%" }}>
                    <Descriptions size="small" column={1}>
                      <Descriptions.Item label="规则版本">
                        {rules.engine_version}
                      </Descriptions.Item>
                      <Descriptions.Item label="年龄门阈值">
                        {Object.entries(rules.age_gate.bands).map(([band, gate]) => (
                          <Tag key={band}>
                            {AGE_BAND_LABELS[band] ?? band}：{gate.min_steps}–{gate.max_steps} 步 / {gate.min_minutes}–{gate.max_minutes} 分钟
                          </Tag>
                        ))}
                      </Descriptions.Item>
                    </Descriptions>
                    <Typography.Title level={5} style={{ marginBottom: 0 }}>
                      Hard Block（{rules.hard_blocks.length}）
                    </Typography.Title>
                    <Table<RuleSummary>
                      rowKey="id"
                      size="small"
                      columns={ruleColumns}
                      dataSource={rules.hard_blocks}
                      pagination={false}
                    />
                    <Typography.Title level={5} style={{ marginBottom: 0 }}>
                      Warning（{rules.warnings.length}）
                    </Typography.Title>
                    <Table<RuleSummary>
                      rowKey="id"
                      size="small"
                      columns={ruleColumns}
                      dataSource={rules.warnings}
                      pagination={false}
                    />
                    <Typography.Title level={5} style={{ marginBottom: 0 }}>
                      内容红线（{rules.content_redlines.length}）
                    </Typography.Title>
                    <Table<RuleSummary>
                      rowKey="id"
                      size="small"
                      columns={ruleColumns}
                      dataSource={rules.content_redlines}
                      pagination={false}
                    />
                  </Space>
                ) : (
                  <Typography.Text type="secondary">暂无规则数据</Typography.Text>
                ),
              },
              {
                key: "sources",
                label: "内容来源",
                children: sources ? (
                  <Space direction="vertical" size="middle" style={{ width: "100%" }}>
                    <Typography.Text type="secondary">
                      内容版本：{sources.content_version}
                    </Typography.Text>
                    <Typography.Title level={5} style={{ marginBottom: 0 }}>
                      活动模板来源（{sources.templates.length}）
                    </Typography.Title>
                    <Table<TemplateSource>
                      rowKey="source_id"
                      size="small"
                      columns={templateColumns}
                      dataSource={sources.templates}
                      pagination={{ pageSize: 10, showSizeChanger: false }}
                    />
                    <Typography.Title level={5} style={{ marginBottom: 0 }}>
                      指南摘录来源（{sources.guidelines.length}）
                    </Typography.Title>
                    <Table<GuidelineSource>
                      rowKey="source_id"
                      size="small"
                      columns={guidelineColumns}
                      dataSource={sources.guidelines}
                      pagination={false}
                    />
                  </Space>
                ) : (
                  <Typography.Text type="secondary">暂无内容来源</Typography.Text>
                ),
              },
              {
                key: "evals",
                label: "评测报告",
                children: (
                  <Table<EvalReport>
                    rowKey="name"
                    size="small"
                    columns={evalColumns}
                    dataSource={evalReports}
                    pagination={false}
                    locale={{ emptyText: "暂无评测报告" }}
                  />
                ),
              },
            ]}
          />
        </Card>
      </div>
    </div>
  );
}
