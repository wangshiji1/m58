import React, { useState, useEffect } from 'react'
import { Routes, Route, Link, useLocation } from 'react-router-dom'
import { Layout, Menu, message } from 'antd'
import {
  UploadOutlined,
  FileTextOutlined,
  SearchOutlined,
  FolderOpenOutlined,
  DashboardOutlined,
  FolderOutlined,
  SettingOutlined
} from '@ant-design/icons'
import Dashboard from './pages/Dashboard'
import DocumentList from './pages/DocumentList'
import DocumentSearch from './pages/DocumentSearch'
import DocumentDetail from './pages/DocumentDetail'
import Archive from './pages/Archive'
import LexiconManagement from './pages/LexiconManagement'
import { healthApi } from './services/api'

const { Header, Sider, Content } = Layout

const App: React.FC = () => {
  const [collapsed, setCollapsed] = useState(false)
  const location = useLocation()

  useEffect(() => {
    healthApi.check().catch(() => {
      message.warning('后端服务未启动，请先启动后端服务')
    })
  }, [])

  const menuItems = [
    { key: '/', icon: <DashboardOutlined />, label: <Link to="/">数据概览</Link> },
    { key: '/documents', icon: <FileTextOutlined />, label: <Link to="/documents">文档列表</Link> },
    { key: '/upload', icon: <UploadOutlined />, label: <Link to="/documents?tab=upload">上传文档</Link> },
    { key: '/search', icon: <SearchOutlined />, label: <Link to="/search">全文检索</Link> },
    { key: '/archive', icon: <FolderOutlined />, label: <Link to="/archive">归档管理</Link> },
    { key: '/lexicon', icon: <SettingOutlined />, label: <Link to="/lexicon">词库管理</Link> }
  ]

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sider
        collapsible
        collapsed={collapsed}
        onCollapse={setCollapsed}
        theme="dark"
        width={220}
      >
        <div
          style={{
            height: 64,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            color: '#fff',
            fontSize: collapsed ? 14 : 18,
            fontWeight: 'bold',
            borderBottom: '1px solid #333'
          }}
        >
          {collapsed ? <FileTextOutlined /> : '文档智能处理'}
        </div>
        <Menu
          theme="dark"
          mode="inline"
          selectedKeys={[location.pathname]}
          items={menuItems}
        />
      </Sider>
      <Layout>
        <Header
          style={{
            background: '#fff',
            padding: '0 24px',
            display: 'flex',
            alignItems: 'center',
            boxShadow: '0 2px 8px rgba(0,0,0,0.06)'
          }}
        >
          <h2 style={{ margin: 0, fontSize: 18 }}>
            {menuItems.find(item => item.key === location.pathname)?.label?.props?.children || '文档智能处理系统'}
          </h2>
        </Header>
        <Content style={{ margin: '24px', padding: '24px', background: '#fff', borderRadius: 8 }}>
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/documents" element={<DocumentList />} />
            <Route path="/documents/:id" element={<DocumentDetail />} />
            <Route path="/search" element={<DocumentSearch />} />
            <Route path="/archive" element={<Archive />} />
            <Route path="/lexicon" element={<LexiconManagement />} />
          </Routes>
        </Content>
      </Layout>
    </Layout>
  )
}

export default App
