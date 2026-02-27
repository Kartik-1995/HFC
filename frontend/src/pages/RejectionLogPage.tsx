import { useState, useEffect } from 'react';
import { Card, Table, Typography, Spin, message } from 'antd';
import type { ColumnsType } from 'antd/es/table';
import { fetchRejectionLog, type RejectionLogEntry } from '../api/review';

export default function RejectionLogPage() {
  const [entries, setEntries] = useState<RejectionLogEntry[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    fetchRejectionLog()
      .then((data) => { if (!cancelled) setEntries(data); })
      .catch((e) => message.error((e as Error).message))
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, []);

  const columns: ColumnsType<RejectionLogEntry> = [
    { title: 'Content ID', dataIndex: 'content_id', key: 'content_id', width: 180, ellipsis: true },
    { title: 'Reason', dataIndex: 'reason', key: 'reason', ellipsis: true },
    {
      title: 'Rejected at',
      dataIndex: 'at',
      key: 'at',
      width: 220,
      render: (v: string) => new Date(v).toLocaleString(),
    },
  ];

  return (
    <Card>
      <Typography.Title level={5} style={{ marginTop: 0 }}>
        Rejection log
      </Typography.Title>
      <Typography.Text type="secondary">
        Rejected drafts and reasons (for audit and decision_log updates).
      </Typography.Text>
      {loading ? (
        <Spin style={{ display: 'block', marginTop: 24 }} />
      ) : (
        <Table
          rowKey={(r) => `${r.content_id}-${r.at}`}
          columns={columns}
          dataSource={entries}
          pagination={{ pageSize: 20 }}
          style={{ marginTop: 16 }}
        />
      )}
    </Card>
  );
}
