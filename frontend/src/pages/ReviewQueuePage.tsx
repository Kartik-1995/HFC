import { useState, useEffect, useCallback } from 'react';
import {
  Card,
  List,
  Typography,
  Space,
  Button,
  Modal,
  Form,
  Input,
  message,
  Spin,
  Result,
  Flex,
  Row,
  Col,
  Segmented,
  DatePicker,
  Alert,
} from 'antd';
import type { Dayjs } from 'dayjs';
import {
  CheckOutlined,
  CloseOutlined,
  PlayCircleOutlined,
  FileTextOutlined,
  SendOutlined,
  CopyOutlined,
  UnorderedListOutlined,
  AppstoreOutlined,
  FileImageOutlined,
  CalendarOutlined,
} from '@ant-design/icons';
import {
  fetchCandidates,
  runPipeline,
  approveCandidate,
  rejectCandidate,
  generateSlackPost,
  postToSlack,
  type CandidateDto,
  type PublishedFilter,
} from '../api/review';
import SlackDraftEditor from '../components/SlackDraftEditor';

const SUMMARY_MAX = 280;

function formatPostedDate(iso: string): string {
  try {
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return iso;
    return d.toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' });
  } catch {
    return iso;
  }
}

export default function ReviewQueuePage() {
  const [candidates, setCandidates] = useState<CandidateDto[]>([]);
  const [viewMode, setViewMode] = useState<'list' | 'grid'>('list');
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [rejectModalOpen, setRejectModalOpen] = useState(false);
  const [slackModalOpen, setSlackModalOpen] = useState(false);
  const [currentCandidate, setCurrentCandidate] = useState<CandidateDto | null>(null);
  const [slackDraft, setSlackDraft] = useState<{ full_text: string } | null>(null);
  const [generatingSlack, setGeneratingSlack] = useState(false);
  const [rejectForm] = Form.useForm();

  const [publishedFilter, setPublishedFilter] = useState<PublishedFilter>('this_week');
  const [customRange, setCustomRange] = useState<[Dayjs, Dayjs] | null>(null);
  const [fallbackMessage, setFallbackMessage] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setFallbackMessage(null);
    try {
      const params: { published_filter: PublishedFilter; start_date?: string; end_date?: string } = {
        published_filter: publishedFilter,
      };
      if (publishedFilter === 'custom' && customRange?.[0] && customRange?.[1]) {
        params.start_date = customRange[0].format('YYYY-MM-DD');
        params.end_date = customRange[1].format('YYYY-MM-DD');
      }
      const data = await fetchCandidates(params);
      setCandidates(data.candidates ?? []);
      setFallbackMessage(data.fallback_used && data.fallback_message ? data.fallback_message : null);
    } catch {
      setCandidates([]);
    } finally {
      setLoading(false);
    }
  }, [publishedFilter, customRange]);

  useEffect(() => {
    load();
  }, [load]);

  const handleSourceArticles = async () => {
    setRunning(true);
    try {
      const result = await runPipeline();
      setCandidates(result.candidates || []);
      setFallbackMessage(null);
      message.success(
        `Sourced ${result.ingested_count} items. Showing top ${(result.candidates || []).length} articles.`
      );
      setPublishedFilter('this_week');
      setCustomRange(null);
    } catch (e) {
      message.error((e as Error).message);
    } finally {
      setRunning(false);
    }
  };

  const handleApprove = async (contentId: string) => {
    try {
      await approveCandidate(contentId);
      message.success('Approved');
      load();
    } catch (e) {
      message.error((e as Error).message);
    }
  };

  const handleReject = async (contentId: string, reason: string) => {
    try {
      await rejectCandidate(contentId, reason);
      message.success('Rejected');
      setRejectModalOpen(false);
      rejectForm.resetFields();
      setCurrentCandidate(null);
      load();
    } catch (e) {
      message.error((e as Error).message);
    }
  };

  const handleWriteSlackPost = async (cand: CandidateDto) => {
    setCurrentCandidate(cand);
    setSlackDraft(null);
    setSlackModalOpen(true);
    setGeneratingSlack(true);
    try {
      const result = await generateSlackPost(cand.content_id);
      setSlackDraft({ full_text: result.full_text });
    } catch (e) {
      message.error((e as Error).message);
      setSlackModalOpen(false);
    } finally {
      setGeneratingSlack(false);
    }
  };

  const handleCopySlackPost = async () => {
    const text = slackDraft?.full_text ?? '';
    if (!text) return;
    try {
      await navigator.clipboard.writeText(text);
      message.success('Copied to clipboard');
    } catch {
      message.error('Copy failed');
    }
  };

  const handlePostToSlack = async () => {
    if (!currentCandidate) return;
    try {
      const result = await postToSlack(currentCandidate.content_id);
      message.success(result.posted_to_slack ? 'Posted to Slack' : 'Queued for Slack');
      setSlackModalOpen(false);
      setCurrentCandidate(null);
      setSlackDraft(null);
      load();
    } catch (e) {
      message.error((e as Error).message);
    }
  };

  return (
    <Space direction="vertical" size="large" style={{ width: '100%' }}>
      <Card>
        <Space style={{ marginBottom: 24 }} wrap>
          <Typography.Title level={5} style={{ margin: 0 }}>
            Interesting articles
          </Typography.Title>
          <Button
            type="primary"
            icon={<PlayCircleOutlined />}
            onClick={handleSourceArticles}
            loading={running}
          >
            Source articles
          </Button>
          <Button onClick={() => load()}>Refresh list</Button>
          {candidates.length > 0 && (
            <Button.Group>
              <Button
                type={viewMode === 'list' ? 'primary' : 'default'}
                icon={<UnorderedListOutlined />}
                onClick={() => setViewMode('list')}
              >
                List
              </Button>
              <Button
                type={viewMode === 'grid' ? 'primary' : 'default'}
                icon={<AppstoreOutlined />}
                onClick={() => setViewMode('grid')}
              >
                Grid
              </Button>
            </Button.Group>
          )}
        </Space>
        <Space align="center" wrap style={{ marginBottom: 16 }}>
          <Typography.Text type="secondary" style={{ marginRight: 8 }}>
            <CalendarOutlined /> Published date:
          </Typography.Text>
          <Segmented
            value={publishedFilter}
            onChange={(v) => {
              const next = v as PublishedFilter;
              setPublishedFilter(next);
              if (next !== 'custom') setCustomRange(null);
            }}
            options={[
              { label: 'Today', value: 'today' },
              { label: 'Yesterday', value: 'yesterday' },
              { label: 'This week', value: 'this_week' },
              { label: 'Custom', value: 'custom' },
            ]}
          />
          {publishedFilter === 'custom' && (
            <DatePicker.RangePicker
              value={customRange ?? undefined}
              onChange={(dates) => setCustomRange(dates ?? null)}
              allowClear
            />
          )}
        </Space>
        {fallbackMessage && (
          <Alert
            type="info"
            message={fallbackMessage}
            showIcon
            style={{ marginBottom: 16 }}
          />
        )}
        {candidates.length > 0 && (
          <Typography.Text type="secondary" style={{ fontSize: 12, display: 'block', marginBottom: 16 }}>
            <strong>Why it sounds interesting</strong> — Rigor: clear methods, evidence & limitations · Cross-domain: interest outside the field · Discussion: substantive replies · Novelty: new approach.
            {publishedFilter === 'today' && ' Showing articles published today.'}
            {publishedFilter === 'yesterday' && ' Showing articles published yesterday.'}
            {publishedFilter === 'this_week' && ' Showing articles from the last 7 days.'}
            {publishedFilter === 'custom' && customRange?.[0] && customRange?.[1] &&
              ` Showing articles from ${customRange[0].format('D MMM YYYY')} to ${customRange[1].format('D MMM YYYY')}.`}
            {publishedFilter === 'custom' && !(customRange?.[0] && customRange?.[1]) && ' Select a date range to filter.'}
          </Typography.Text>
        )}
        {loading ? (
          <Spin />
        ) : candidates.length === 0 ? (
          <Result
            status="info"
            title="No articles yet"
            subTitle="Click “Source articles” to fetch and score articles from arXiv and other feeds."
            extra={
              <Button type="primary" icon={<PlayCircleOutlined />} onClick={handleSourceArticles} loading={running}>
                Source articles
              </Button>
            }
          />
        ) : (
          (() => {
            const displayList = candidates.slice(0, 10);
            if (viewMode === 'grid') {
              return (
                <Row gutter={[16, 16]}>
                  {displayList.map((item) => (
                    <Col xs={24} sm={24} md={12} lg={8} key={item.content_id}>
                      <Card
                        size="small"
                        style={{ marginBottom: 0, height: '100%' }}
                        styles={{ body: { padding: 16 } }}
                        cover={
                          item.image_url ? (
                            <img src={item.image_url} alt="" style={{ height: 160, objectFit: 'cover' }} />
                          ) : (
                            <div
                              style={{
                                height: 160,
                                background: 'linear-gradient(135deg, #f0f0f0 0%, #e8e8e8 100%)',
                                display: 'flex',
                                alignItems: 'center',
                                justifyContent: 'center',
                                color: '#bfbfbf',
                              }}
                            >
                              <FileImageOutlined style={{ fontSize: 40 }} />
                            </div>
                          )
                        }
                      >
                        <Typography.Text
                          style={{ fontSize: 12, fontWeight: 600, letterSpacing: '0.04em', color: '#8c8c8c', display: 'block', marginBottom: 6 }}
                        >
                          {item.domain}
                          {item.source_name && (
                            <Typography.Text type="secondary" style={{ marginLeft: 8, fontWeight: 500 }}>· {item.source_name}</Typography.Text>
                          )}
                          {item.published_at && (
                            <Typography.Text type="secondary" style={{ marginLeft: 8, fontWeight: 500 }}>· Published {formatPostedDate(item.published_at)}</Typography.Text>
                          )}
                        </Typography.Text>
                        <Typography.Link href={item.url} target="_blank" rel="noopener noreferrer" style={{ fontSize: 16, fontWeight: 600, marginBottom: 8, display: 'block', lineHeight: 1.35 }}>
                          {item.title}
                        </Typography.Link>
                        <Typography.Paragraph type="secondary" style={{ marginBottom: 10, fontSize: 14, lineHeight: 1.5 }} ellipsis={{ rows: 2 }}>
                          {item.summary?.slice(0, SUMMARY_MAX)}{item.summary && item.summary.length > SUMMARY_MAX ? '…' : ''}
                        </Typography.Paragraph>
                        <Typography.Text type="secondary" style={{ fontSize: 12, fontStyle: 'italic' }}>
                          <strong style={{ fontStyle: 'normal', color: '#595959' }}>Why:</strong> {item.why_interesting}
                        </Typography.Text>
                        <Space direction="vertical" style={{ width: '100%', marginTop: 12 }} size="small">
                          <Button type="primary" size="small" icon={<CheckOutlined />} onClick={() => handleApprove(item.content_id)} disabled={item.status !== 'pending'} block>Approve</Button>
                          <Button size="small" danger icon={<CloseOutlined />} onClick={() => { setCurrentCandidate(item); rejectForm.setFieldsValue({ reason: '' }); setRejectModalOpen(true); }} disabled={item.status !== 'pending'} block>Reject</Button>
                          <Button size="small" icon={<FileTextOutlined />} onClick={() => handleWriteSlackPost(item)} block>Write Slack post</Button>
                        </Space>
                      </Card>
                    </Col>
                  ))}
                </Row>
              );
            }
            return (
          <List
            itemLayout="vertical"
            dataSource={displayList}
            rowKey="content_id"
            split={false}
            renderItem={(item) => (
              <Card
                size="small"
                style={{ marginBottom: 16 }}
                styles={{ body: { padding: '20px 24px' } }}
              >
                <Flex justify="space-between" align="flex-start" gap={24} wrap="wrap">
                  {item.image_url ? (
                    <img
                      src={item.image_url}
                      alt=""
                      style={{ width: 160, height: 120, objectFit: 'cover', flexShrink: 0, borderRadius: 8 }}
                    />
                  ) : (
                    <div
                      style={{
                        width: 160,
                        height: 120,
                        background: 'linear-gradient(135deg, #f0f0f0 0%, #e8e8e8 100%)',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        color: '#bfbfbf',
                        flexShrink: 0,
                        borderRadius: 8,
                      }}
                    >
                      <FileImageOutlined style={{ fontSize: 28 }} />
                    </div>
                  )}
                  <Flex vertical style={{ flex: 1, minWidth: 0 }}>
                    <Typography.Text
                      style={{
                        fontSize: 12,
                        fontWeight: 600,
                        letterSpacing: '0.04em',
                        color: '#8c8c8c',
                        marginBottom: 6,
                        display: 'block',
                      }}
                    >
                      {item.domain}
                      {item.source_name && (
                        <Typography.Text type="secondary" style={{ marginLeft: 8, fontWeight: 500 }}>
                          · {item.source_name}
                        </Typography.Text>
                      )}
                      {item.source_id === 'user_submitted' && !item.source_name && (
                        <Typography.Text type="secondary" style={{ marginLeft: 8, fontWeight: 500 }}>
                          · User submitted
                        </Typography.Text>
                      )}
                      {item.published_at && (
                        <Typography.Text type="secondary" style={{ marginLeft: 8, fontWeight: 500 }}>
                          · Published {formatPostedDate(item.published_at)}
                        </Typography.Text>
                      )}
                    </Typography.Text>
                    <Typography.Link
                      href={item.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      style={{
                        fontSize: 18,
                        fontWeight: 600,
                        color: 'inherit',
                        marginBottom: 8,
                        display: 'block',
                        lineHeight: 1.35,
                      }}
                    >
                      {item.title}
                    </Typography.Link>
                    <Typography.Paragraph
                      type="secondary"
                      style={{
                        marginBottom: 10,
                        fontSize: 14,
                        lineHeight: 1.5,
                      }}
                      ellipsis={{ rows: 2 }}
                    >
                      {item.summary?.slice(0, SUMMARY_MAX)}
                      {item.summary && item.summary.length > SUMMARY_MAX ? '…' : ''}
                    </Typography.Paragraph>
                    <Typography.Text
                      type="secondary"
                      style={{ fontSize: 13, fontStyle: 'italic' }}
                    >
                      <strong style={{ fontStyle: 'normal', color: '#595959' }}>
                        Why it sounds interesting:
                      </strong>{' '}
                      <span title="Rigor = methods & evidence; Cross-domain = interest outside the field; Discussion = substantive replies; Novelty = new approach">
                        {item.why_interesting}
                      </span>
                    </Typography.Text>
                    {item.user_why_interesting && (
                      <Typography.Text
                        type="secondary"
                        style={{ fontSize: 12, display: 'block', marginTop: 6 }}
                      >
                        <strong style={{ color: '#595959' }}>User said:</strong> {item.user_why_interesting}
                      </Typography.Text>
                    )}
                  </Flex>
                  <Space direction="vertical" align="flex-end" style={{ flexShrink: 0 }}>
                    <Button
                      type="primary"
                      size="small"
                      icon={<CheckOutlined />}
                      onClick={() => handleApprove(item.content_id)}
                      disabled={item.status !== 'pending'}
                    >
                      Approve
                    </Button>
                    <Button
                      size="small"
                      danger
                      icon={<CloseOutlined />}
                      onClick={() => {
                        setCurrentCandidate(item);
                        rejectForm.setFieldsValue({ reason: '' });
                        setRejectModalOpen(true);
                      }}
                      disabled={item.status !== 'pending'}
                    >
                      Reject
                    </Button>
                    <Button
                      size="small"
                      icon={<FileTextOutlined />}
                      onClick={() => handleWriteSlackPost(item)}
                    >
                      Write Slack post
                    </Button>
                  </Space>
                </Flex>
              </Card>
            )}
          />
            );
          })()
        )}
      </Card>

      <Modal
        title="Reject article"
        open={rejectModalOpen}
        onCancel={() => { setRejectModalOpen(false); setCurrentCandidate(null); rejectForm.resetFields(); }}
        onOk={() =>
          rejectForm.validateFields().then((v) => currentCandidate && handleReject(currentCandidate.content_id, v.reason ?? ''))
        }
        okText="Reject"
        okButtonProps={{ danger: true }}
        destroyOnClose
      >
        <Form form={rejectForm} layout="vertical">
          <Form.Item name="reason" label="Reason (optional)">
            <Input.TextArea rows={3} placeholder="e.g. Too niche, low rigor" />
          </Form.Item>
        </Form>
      </Modal>

      <Modal
        title="Slack post"
        open={slackModalOpen}
        onCancel={() => { setSlackModalOpen(false); setCurrentCandidate(null); setSlackDraft(null); }}
        footer={
          <Space>
            <Button icon={<CopyOutlined />} onClick={handleCopySlackPost} disabled={!slackDraft}>
              Copy to clipboard
            </Button>
            <Button type="primary" icon={<SendOutlined />} onClick={handlePostToSlack} disabled={!slackDraft}>
              Post to Slack
            </Button>
          </Space>
        }
        width={640}
        destroyOnClose
      >
        {generatingSlack ? (
          <Spin tip="Generating post…" />
        ) : slackDraft ? (
          <SlackDraftEditor
            value={slackDraft.full_text}
            onChange={(text) => setSlackDraft({ full_text: text })}
            placeholder="Slack post (use toolbar for *bold*, _italic_, links, bullets, emojis…)"
            rows={14}
          />
        ) : null}
      </Modal>
    </Space>
  );
}
