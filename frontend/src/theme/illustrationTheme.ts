import { theme } from 'antd';

export const illustrationTheme = {
  algorithm: theme.defaultAlgorithm,
  token: {
    colorPrimary: '#6366f1',
    colorSuccess: '#4ade80',
    colorWarning: '#fb923c',
    colorError: '#f87171',
    colorInfo: '#60a5fa',

    borderRadius: 12,
    borderRadiusLG: 16,
    borderRadiusSM: 8,

    colorBgContainer: '#ffffff',
    colorBgLayout: '#f5f3ff',
    colorBgElevated: '#faf9ff',

    fontFamily: "'Inter', 'DM Sans', sans-serif",
    fontSize: 14,
    fontSizeLG: 16,

    colorBorder: '#e5e7eb',
    colorBorderSecondary: '#f3f4f6',

    padding: 16,
    paddingLG: 24,

    boxShadow: '0 4px 24px rgba(99, 102, 241, 0.08)',
    boxShadowSecondary: '0 2px 12px rgba(0, 0, 0, 0.06)',

    motionDurationMid: '0.2s',
    motionDurationSlow: '0.3s',
  },
  components: {
    Button: {
      borderRadius: 10,
      paddingInline: 20,
      fontWeight: 500,
      primaryShadow: '0 4px 12px rgba(99, 102, 241, 0.25)',
    },
    Card: {
      borderRadius: 16,
      boxShadow: '0 4px 24px rgba(99, 102, 241, 0.07)',
      paddingLG: 24,
    },
    Input: {
      borderRadius: 10,
      paddingBlock: 8,
    },
    Select: {
      borderRadius: 10,
    },
    Modal: {
      borderRadius: 16,
    },
    Drawer: {
      borderRadius: 16,
    },
    Table: {
      borderRadius: 12,
      headerBg: '#f5f3ff',
    },
    Form: {
      itemMarginBottom: 20,
    },
    Menu: {
      borderRadius: 10,
      itemBorderRadius: 8,
    },
    Tag: {
      borderRadius: 6,
    },
    Badge: {
      borderRadius: 10,
    },
    Notification: {
      borderRadius: 14,
    },
    Message: {
      borderRadius: 10,
    },
  },
};
