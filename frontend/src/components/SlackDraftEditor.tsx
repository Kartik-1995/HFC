/**
 * Editable Slack post draft with a toolbar that inserts Slack mrkdwn formatting.
 * Slack format: *bold* _italic_ ~strikethrough~ `code` <url|link text> • bullets
 */

import { useRef, useCallback } from 'react';
import { Space, Button, Input, Tooltip, Dropdown, Typography } from 'antd';
import type { MenuProps } from 'antd';
import {
  BoldOutlined,
  ItalicOutlined,
  LinkOutlined,
  UnorderedListOutlined,
  SmileOutlined,
  StrikethroughOutlined,
  CodeOutlined,
} from '@ant-design/icons';

const SLACK_EMOJIS = [
  { label: '🧠', key: 'brain' },
  { label: '🔄', key: 'recycle' },
  { label: '❌', key: 'x' },
  { label: '✨', key: 'sparkles' },
  { label: '📌', key: 'pushpin' },
  { label: '💡', key: 'bulb' },
  { label: '🔗', key: 'link' },
  { label: '👍', key: 'thumbsup' },
  { label: '📢', key: 'mega' },
  { label: '📄', key: 'page' },
];

export interface SlackDraftEditorProps {
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
  rows?: number;
  disabled?: boolean;
}

function insertAtSelection(
  value: string,
  start: number,
  end: number,
  before: string,
  after: string,
  cursorAfter?: boolean
): { newValue: string; newStart: number; newEnd: number } {
  const selected = value.slice(start, end);
  const newText = before + selected + after;
  const newValue = value.slice(0, start) + newText + value.slice(end);
  const newEnd = start + newText.length;
  const newStart = cursorAfter ? newEnd : start + before.length;
  return { newValue, newStart, newEnd };
}

function insertAtCursor(value: string, pos: number, text: string): { newValue: string; newStart: number; newEnd: number } {
  const newValue = value.slice(0, pos) + text + value.slice(pos);
  const newStart = pos + text.length;
  return { newValue, newStart, newEnd: newStart };
}

export default function SlackDraftEditor({ value, onChange, placeholder, rows = 14, disabled }: SlackDraftEditorProps) {
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const getSelection = useCallback((): { start: number; end: number } => {
    const el = textareaRef.current;
    if (!el) return { start: 0, end: 0 };
    return { start: el.selectionStart, end: el.selectionEnd };
  }, []);

  const setSelection = useCallback((start: number, end: number) => {
    const el = textareaRef.current;
    if (!el) return;
    el.focus();
    requestAnimationFrame(() => {
      el.setSelectionRange(start, end);
    });
  }, []);

  const applyFormat = useCallback(
    (before: string, after: string = before, cursorAfter?: boolean) => {
      const { start, end } = getSelection();
      const { newValue, newStart, newEnd } = insertAtSelection(value, start, end, before, after, cursorAfter);
      onChange(newValue);
      setSelection(newStart, newEnd);
    },
    [value, onChange, getSelection, setSelection]
  );

  const insertText = useCallback(
    (text: string) => {
      const { start } = getSelection();
      const { newValue, newStart, newEnd } = insertAtCursor(value, start, text);
      onChange(newValue);
      setSelection(newStart, newEnd);
    },
    [value, onChange, getSelection, setSelection]
  );

  const handleBold = () => applyFormat('*');
  const handleItalic = () => applyFormat('_');
  const handleStrike = () => applyFormat('~');
  const handleCode = () => applyFormat('`');

  const handleLink = () => {
    const { start, end } = getSelection();
    const selected = value.slice(start, end).trim() || 'link';
    const url = prompt('Enter URL:', 'https://');
    if (url == null) return;
    const newText = `<${url.trim()}|${selected}>`;
    const newValue = value.slice(0, start) + newText + value.slice(end);
    onChange(newValue);
    setSelection(start + newText.length, start + newText.length);
  };

  const handleBullet = () => {
    const { start, end } = getSelection();
    const lines = value.slice(start, end).split('\n');
    const bulleted = lines.map((line) => (line.trim() ? `• ${line.trim()}` : '•')).join('\n');
    const newValue = value.slice(0, start) + bulleted + value.slice(end);
    onChange(newValue);
    setSelection(start, start + bulleted.length);
  };

  const emojiMenuItems: MenuProps['items'] = SLACK_EMOJIS.map((e) => ({
    key: e.key,
    label: (
      <span style={{ fontSize: 18 }} onClick={() => insertText(e.label)}>
        {e.label}
      </span>
    ),
  }));

  return (
    <div style={{ border: '1px solid #d9d9d9', borderRadius: 6, overflow: 'hidden' }}>
      <div
        style={{
          padding: '8px 12px',
          background: '#fafafa',
          borderBottom: '1px solid #d9d9d9',
          display: 'flex',
          flexWrap: 'wrap',
          gap: 4,
          alignItems: 'center',
        }}
      >
        <Space size="small" wrap>
          <Tooltip title="Bold (*text*)">
            <Button type="text" size="small" icon={<BoldOutlined />} onClick={handleBold} disabled={disabled} />
          </Tooltip>
          <Tooltip title="Italic (_text_)">
            <Button type="text" size="small" icon={<ItalicOutlined />} onClick={handleItalic} disabled={disabled} />
          </Tooltip>
          <Tooltip title="Strikethrough (~text~)">
            <Button type="text" size="small" icon={<StrikethroughOutlined />} onClick={handleStrike} disabled={disabled} />
          </Tooltip>
          <Tooltip title="Code (`code`)">
            <Button type="text" size="small" icon={<CodeOutlined />} onClick={handleCode} disabled={disabled} />
          </Tooltip>
          <Tooltip title="Link (&lt;url|text&gt;)">
            <Button type="text" size="small" icon={<LinkOutlined />} onClick={handleLink} disabled={disabled} />
          </Tooltip>
          <Tooltip title="Bullet list (•)">
            <Button type="text" size="small" icon={<UnorderedListOutlined />} onClick={handleBullet} disabled={disabled} />
          </Tooltip>
          <Dropdown menu={{ items: emojiMenuItems }} trigger={['click']} disabled={disabled}>
            <Button type="text" size="small" icon={<SmileOutlined />} />
          </Dropdown>
        </Space>
        <Typography.Text type="secondary" style={{ fontSize: 11, marginLeft: 8 }}>
          Slack format: *bold* _italic_ • bullets &lt;url|text&gt;
        </Typography.Text>
      </div>
      <Input.TextArea
        ref={textareaRef}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        rows={rows}
        disabled={disabled}
        style={{ border: 'none', borderRadius: 0 }}
        styles={{ textarea: { fontFamily: 'inherit' } }}
      />
    </div>
  );
}
