import { Layout, Typography, Menu } from 'antd';
import { FileTextOutlined, UnorderedListOutlined, LinkOutlined } from '@ant-design/icons';
import { Link, Outlet, useLocation } from 'react-router-dom';

const { Header, Content } = Layout;
const { Title } = Typography;

const navItems = [
  { key: '/', label: <Link to="/">Review queue</Link>, icon: <FileTextOutlined /> },
  { key: '/submit', label: <Link to="/submit">Submit article</Link>, icon: <LinkOutlined /> },
  { key: '/rejections', label: <Link to="/rejections">Rejection log</Link>, icon: <UnorderedListOutlined /> },
];

export default function App() {
  const { pathname } = useLocation();
  return (
    <Layout style={{ minHeight: '100vh', background: 'transparent' }}>
      <Header
        style={{
          display: 'flex',
          alignItems: 'center',
          background: '#fff',
          paddingInline: 24,
          boxShadow: '0 2px 12px rgba(0, 0, 0, 0.06)',
        }}
      >
        <Title level={4} style={{ margin: 0, marginRight: 32 }}>
          HFC Research — Oscar Review
        </Title>
        <Menu
          mode="horizontal"
          selectedKeys={[pathname]}
          items={navItems}
          style={{ flex: 1, borderBottom: 'none', minWidth: 0 }}
        />
      </Header>
      <Content style={{ padding: 24 }}>
        <Outlet />
      </Content>
    </Layout>
  );
}
