import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import {
  Alert,
  Button,
  Card,
  Col,
  Row,
  Table,
  Tag,
  Typography,
} from "antd";
import type { TableColumnsType } from "antd";
import { AppHeader } from "../../components/AppHeader";
import { api } from "../../api/endpoints";
import { formatApiError } from "../../api/client";
import { FEEDBACK_LABELS } from "../../constants";
import type { ClassOverview, RecentFeedbackItem } from "../../api/types";

const DISTRIBUTION_LABELS: Array<{ key: keyof ClassOverview["task_status_distribution"]; label: string }> = [
  { key: "not_viewed", label: "未查看（无反馈的有效任务）" },
  { key: "done", label: "已完成" },
  { key: "partial", label: "部分完成" },
  { key: "not_done", label: "未完成" },
  { key: "expired", label: "已过期" },
  { key: "revoked", label: "已撤销" },
];

export default function TeacherClassOverviewPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [overview, setOverview] = useState<ClassOverview | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      if (!id) {
        setError("缺少班级 ID");
        setLoading(false);
        return;
      }
      setLoading(true);
      try {
        const response = await api.classOverview(id);
        if (!cancelled) setOverview(response);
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
  }, [id]);

  const feedbackColumns: TableColumnsType<RecentFeedbackItem> = [
    { title: "活动", dataIndex: "activity_title", key: "activity_title" },
    {
      title: "反馈状态",
      dataIndex: "status",
      key: "status",
      render: (value: string) => (
        <Tag color={value === "done" ? "green" : value === "partial" ? "blue" : "default"}>
          {FEEDBACK_LABELS[value] ?? value}
        </Tag>
      ),
    },
    {
      title: "反馈摘要",
      dataIndex: "feedback_text",
      key: "feedback_text",
      render: (value: string | null) => value || "（无文字反馈）",
    },
    {
      title: "反馈时间",
      dataIndex: "created_at",
      key: "created_at",
      render: (value: string) =>
        value ? new Date(value).toLocaleString() : "-",
    },
  ];

  return (
    <div>
      <AppHeader
        title="班级匿名汇总"
        extra={
          <Button onClick={() => navigate("/teacher/activities")}>
            返回活动列表
          </Button>
        }
      />
      <div className="page-container">
        <Alert
          type="info"
          showIcon
          message="本页仅展示匿名汇总，不包含幼儿个体信息、排名、横向比较或发展诊断；家长反馈仅本班教师可见。"
          style={{ marginBottom: 16 }}
        />
        {error ? (
          <Alert
            type="error"
            showIcon
            message={error}
            style={{ marginBottom: 16 }}
          />
        ) : null}
        <Card loading={loading} className="page-card" title="班级概览">
          {overview ? (
            <>
              <Row gutter={[16, 16]}>
                <Col xs={12} md={8}>
                  <Card size="small">
                    <Typography.Text type="secondary">活动总数</Typography.Text>
                    <Typography.Title level={3} style={{ margin: 0 }}>
                      {overview.activity_count}
                    </Typography.Title>
                  </Card>
                </Col>
                <Col xs={12} md={8}>
                  <Card size="small">
                    <Typography.Text type="secondary">已确认活动</Typography.Text>
                    <Typography.Title level={3} style={{ margin: 0 }}>
                      {overview.approved_activity_count}
                    </Typography.Title>
                  </Card>
                </Col>
                <Col xs={12} md={8}>
                  <Card size="small">
                    <Typography.Text type="secondary">家长任务总数</Typography.Text>
                    <Typography.Title level={3} style={{ margin: 0 }}>
                      {overview.parent_task_count}
                    </Typography.Title>
                  </Card>
                </Col>
              </Row>
              <Typography.Title level={5} style={{ marginTop: 24 }}>
                家长任务状态分布
              </Typography.Title>
              <Row gutter={[12, 12]}>
                {DISTRIBUTION_LABELS.map((item) => (
                  <Col xs={12} md={8} lg={4} key={item.key}>
                    <Card size="small">
                      <Typography.Text type="secondary">{item.label}</Typography.Text>
                      <div style={{ fontSize: 22, fontWeight: 600 }}>
                        {overview.task_status_distribution[item.key]}
                      </div>
                    </Card>
                  </Col>
                ))}
              </Row>
              <Typography.Title level={5} style={{ marginTop: 24 }}>
                最近反馈
              </Typography.Title>
              <Table<RecentFeedbackItem>
                rowKey={(record) => record.task_id}
                size="small"
                columns={feedbackColumns}
                dataSource={overview.recent_feedback}
                pagination={false}
                locale={{ emptyText: "暂无家长反馈" }}
              />
            </>
          ) : (
            <Typography.Text type="secondary">暂无汇总数据</Typography.Text>
          )}
        </Card>
      </div>
    </div>
  );
}
