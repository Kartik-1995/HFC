import React from 'react';
import ReactDOM from 'react-dom/client';
import { ConfigProvider } from 'antd';
import { illustrationTheme } from './theme/illustrationTheme';
import Root from './Router';
import './index.css';

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <ConfigProvider theme={illustrationTheme}>
      <Root />
    </ConfigProvider>
  </React.StrictMode>
);
