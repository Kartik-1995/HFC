import { useState, useEffect } from 'react';
import { Card, Form, Input, Button, Typography, Space, List, Tag, message, Spin } from 'antd';
import { LinkOutlined, SendOutlined } from '@ant-design/icons';
import { submitArticle, fetchSubmissions, type SubmissionDto } from '../api/review';

const { Title, Text } = Typography;
const { TextArea } = Input;

export default function SubmitArticlePage() {
  const [submitting, setSubmitting] = useState(false);
  const [loadingList, setLoadingList] = useState(true);
  const [submissions, setSubmissions] = useState<SubmissionDto[]>([]);
  const [form] = Form.useForm();

  const loadSubmissions = async () => {
    setLoadingList(true);
    try {
      const data = await fetchSubmissions(50);
      setSubmissions(data);
    } catch {
      setSubmissions([]);
    } finally {
      setLoadingList(false);
    }
  };

  useEffect(() => {
    loadSubmissions();
  }, []);

  const onFinish = async (values: { url: string; why_interesting: string }) => {
    setSubmitting(true);
    try {
      await submitArticle(values.url.trim(), values.why_interesting?.trim() ?? '');
      message.success('Article submitted. It will be considered in the next pipeline run.');
      form.resetFields();
      loadSubmissions();
    } catch (e) {
      message.error((e as Error).message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Space direction="vertical" size="large" style={{ width: '100%', maxWidth: 640 }}>
      <Title level={4}>Submit an article</Title>
      <Text type="secondary">
        Share a link and why it’s interesting. Submissions are merged into the recommendation pipeline and help improve future picks.
      </Text>
      <Card>
        <Form
          form={form}
          layout="vertical"
          onFinish={onFinish}
          requiredMark={false}
        >
          <Form.Item
            name="url"
            label="Article URL"
            rules={[{ required: true, message: 'Enter the article URL' }, { type: 'url', message: 'Enter a valid URL' }]}
          >
            <Input
              prefix={<LinkOutlined style={{ color: 'rgba(0,0,0,.25)' }} />}
              placeholder="https://..."
              size="large"
            />
          </Form.Item>
          <Form.Item
            name="why_interesting"
            label="Why is this interesting?"
            rules={[{ required: true, message: 'Tell us why it’s worth reading' }]}
          >
            <TextArea
              rows={4}
              placeholder="e.g. Novel method, strong discussion potential, cross-domain implications..."
              maxLength={2000}
              showCount
            />
          </Form.Item>
          <Form.Item>
            <Button type="primary" htmlType="submit" icon={<SendOutlined />} loading={submitting}>
              Submit
            </Button>
          </Form.Item>
        </Form>
      </Card>

      <Title level={5}>Recent submissions</Title>
      {loadingList ? (
        <Spin />
      ) : submissions.length === 0 ? (
        <Text type="secondary">No submissions yet.</Text>
      ) : (
        <List
          dataSource={submissions}
          renderItem={(s) => (
            <List.Item>
              <List.Item.Meta
                title={
                  <Space>
                    <a href={s.url} target="_blank" rel="noopener noreferrer">
                      {s.title || s.url}
                    </a>
                    <Tag color={s.status === 'pending' ? 'blue' : s.status === 'posted' ? 'green' : 'default'}>
                      {s.status}
                    </Tag>
                  </Space>
                }
                description={
                  <Text type="secondary" style={{ whiteSpace: 'pre-wrap' }}>
                    {s.why_interesting}
                  </Text>
                }
              />
            </List.Item>
          )}
        />
      )}
    </Space>
  );
}
