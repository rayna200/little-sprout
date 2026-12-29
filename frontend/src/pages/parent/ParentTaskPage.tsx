import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import {
  Alert,
  Button,
  Card,
  Divider,
  Input,
  Radio,
  Result,
  Space,
  Spin,
  Tag,
  Typography,
  message,
} from "antd";
import { ApiError, formatApiError } from "../../api/client";
import { api } from "../../api/endpoints";
import { AGE_BAND_LABELS, FEEDBACK_LABELS, PARENT_PRIVACY_NOTICE } from "../../constants";
import type { FeedbackStatus, ParentPublicTask } from "../../api/types";

export default function ParentTaskPage() {
  const { token } = useParams<{ token: string }>();
  const [task, setTask] = useState<ParentPublicTask | null>(null);
  const [loading, setLoading] = useState(true);
  const [notFound, setNotFound] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [feedbackStatus, setFeedbackStatus] = useState<FeedbackStatus>("done");
  const [feedbackText, setFeedbackText] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      if (!token) {
        setNotFound(true);
        setLoading(false);
        return;
      }
      setLoading(true);
      setNotFound(false);
      setError(null);
      try {
        const response = await api.getParentTask(token);
        if (cancelled) return;
        setTask(response);
        setFeedbackStatus(response.feedback_status ?? "done");
        setFeedbackText(response.feedback_text ?? "");
      } catch (err) {
        if (cancelled) return;
        if (
          err instanceof ApiError &&
          (err.code === "TASK_NOT_FOUND" || err.status === 404)
        ) {
          setNotFound(true);
        } else {
          setError(formatApiError(err));
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    };
    void load();
    return () => {
      cancelled = true;
    };
  }, [token]);

  const handleSubmit = async () => {
    if (!token || !task) return;
    setSubmitting(true);
    setError(null);
    try {
      const trimmed = feedbackText.trim();
      const response = await api.submitParentFeedback(token, {
        status: feedbackStatus,
        feedback_text: trimmed === "" ? null : feedbackText,
      });
      setTask((prev) =>
        prev
          ? {
              ...prev,
              feedback_status: response.status,
              feedback_text: response.feedback_text,
            }
          : prev,
      );
      message.success("反馈已提交，感谢您的参与！");
    } catch (err) {
      if (
        err instanceof ApiError &&
        (err.code === "TASK_NOT_FOUND" || err.status === 404)
      ) {
        setNotFound(true);
      } else {
        setError(formatApiError(err));
      }
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return (
      <div className="parent-page" style={{ textAlign: "center", paddingTop: 64 }}>
        <Spin size="large" />
      </div>
    );
  }

  if (notFound) {
    return (
      <div className="parent-page">
        <Result
          status="404"
          title="任务不存在或已失效"
          subTitle="请向老师确认链接是否正确，或联系老师重新发送。"
        />
      </div>
    );
  }

  if (!task) {
    return (
      <div className="parent-page">
        {error ? (
          <Alert type="error" showIcon message={error} />
        ) : (
          <Alert type="warning" showIcon message="任务加载失败，请稍后重试。" />
        )}
      </div>
    );
  }

  return (
    <div className="parent-page">
      <Card
        className="parent-card"
        title="亲子科学小任务"
        extra={<Tag color="green">教师已确认</Tag>}
      >
        <Space direction="vertical" size="middle" style={{ width: "100%" }}>
          {error ? (
            <Alert
              type="error"
              showIcon
              message={error}
              closable
              onClose={() => setError(null)}
            />
          ) : null}
          <div>
            <Typography.Title level={4} style={{ marginBottom: 4 }}>
              {task.title}
            </Typography.Title>
            <Typography.Text type="secondary">
              适用年龄：{AGE_BAND_LABELS[task.age_band] ?? task.age_band}
            </Typography.Text>
          </div>

          <div>
            <Typography.Title level={5} style={{ marginBottom: 4 }}>
              家庭延伸任务
            </Typography.Title>
            <Typography.Paragraph style={{ marginBottom: 0 }}>
              {task.home_extension}
            </Typography.Paragraph>
          </div>

          <div>
            <Typography.Title level={5} style={{ marginBottom: 4 }}>
              活动材料
            </Typography.Title>
            <Space wrap>
              {task.materials.map((item) => (
                <Tag key={item}>{item}</Tag>
              ))}
            </Space>
          </div>

          <div>
            <Typography.Title level={5} style={{ marginBottom: 4 }}>
              安全提醒
            </Typography.Title>
            <ul className="list-compact">
              {task.safety_notes.map((note, index) => (
                <li key={`${note}-${index}`}>{note}</li>
              ))}
            </ul>
          </div>

          <Alert
            type="info"
            showIcon
            message="AI 辅助生成，教师已确认；演示内容待教研复核。"
          />

          {task.feedback_status ? (
            <Alert
              type="success"
              showIcon
              message={`您已提交的反馈：${FEEDBACK_LABELS[task.feedback_status] ?? task.feedback_status}${
                task.feedback_text ? ` — ${task.feedback_text}` : ""
              }`}
            />
          ) : null}

          <Divider style={{ margin: "8px 0" }} />
          <div>
            <Typography.Title level={5} style={{ marginBottom: 8 }}>
              活动反馈（每个任务仅保留最新一次反馈）
            </Typography.Title>
            <Radio.Group
              value={feedbackStatus}
              onChange={(event) => setFeedbackStatus(event.target.value as FeedbackStatus)}
              style={{ marginBottom: 12 }}
            >
              <Space wrap>
                <Radio value="done">已完成</Radio>
                <Radio value="partial">部分完成</Radio>
                <Radio value="not_done">未完成</Radio>
              </Space>
            </Radio.Group>
            <Input.TextArea
              value={feedbackText}
              onChange={(event) => setFeedbackText(event.target.value)}
              maxLength={300}
              showCount
              rows={3}
              placeholder="可选：简单写一句活动感受（最多 300 字）"
            />
            <Alert
              type="warning"
              showIcon
              message={PARENT_PRIVACY_NOTICE}
              style={{ marginTop: 12 }}
            />
            <Button
              type="primary"
              block
              size="large"
              loading={submitting}
              onClick={() => void handleSubmit()}
              style={{ marginTop: 12 }}
            >
              提交反馈
            </Button>
          </div>
          <Typography.Text type="secondary" className="muted-text">
            本页面无需注册账号，反馈仅用于教师了解活动情况，不会公开或排名。
          </Typography.Text>
        </Space>
      </Card>
    </div>
  );
}
