import React, { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Card,
  Input,
  Select,
  Button,
  Space,
  Table,
  Tag,
  message,
  Empty,
  Tooltip
} from 'antd'
import {
  SearchOutlined,
  EyeOutlined,
  DownloadOutlined,
  FileWordOutlined,
  FilePdfOutlined,
  FileTextOutlined
} from '@ant-design/icons'
import dayjs from 'dayjs'
import { documentApi, categoryApi } from '@/services/api'
import type { Document, Category } from '@/types'

const { Search } = Input
const { Option } = Select

const DocumentSearch: React.FC = () => {
  const navigate = useNavigate()
  const [query, setQuery] = useState('')
  const [documents, setDocuments] = useState<Document[]>([])
  const [loading, setLoading] = useState(false)
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [pageSize] = useState(20)
  const [categories, setCategories] = useState<Category[]>([])
  const [selectedCategory, setSelectedCategory] = useState<string>()
  const [hasSearched, setHasSearched] = useState(false)

  useEffect(() => {
    fetchCategories()
  }, [])

  const fetchCategories = async () => {
    try {
      const res = await categoryApi.list()
      setCategories(res.data)
    } catch (error) {
      console.error('获取类目失败:', error)
    }
  }

  const handleSearch = async (pageNum: number = 1) => {
    if (!query.trim()) {
      message.warning('请输入搜索关键词')
      return
    }
    try {
      setLoading(true)
      setHasSearched(true)
      const res = await documentApi.search(
        {
          query: query.trim(),
          category: selectedCategory,
          archived: false
        },
        { page: pageNum, page_size: pageSize }
      )
      setDocuments(res.data.items)
      setTotal(res.data.total)
      setPage(pageNum)
    } catch (error) {
      console.error('搜索失败:', error)
      message.error('搜索失败')
    } finally {
      setLoading(false)
    }
  }

  const handleDownload = async (doc: Document) => {
    try {
      const res = await documentApi.download(doc.id)
      const url = window.URL.createObjectURL(new Blob([res.data]))
      const link = document.createElement('a')
      link.href = url
      link.download = doc.filename
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
      window.URL.revokeObjectURL(url)
    } catch (error) {
      console.error('下载失败:', error)
      message.error('下载失败')
    }
  }

  const highlightText = (text: string, keyword: string) => {
    if (!keyword || !text) return text
    const parts = text.split(new RegExp(`(${keyword})`, 'gi'))
    return parts.map((part, idx) =>
      part.toLowerCase() === keyword.toLowerCase()
        ? <mark key={idx} style={{ background: '#fff7e6', padding: '0 2px' }}>{part}</mark>
        : part
    )
  }

  const getFileIcon = (fileType: string) => {
    if (fileType.includes('Word')) return <FileWordOutlined style={{ color: '#2b579a', fontSize: 20 }} />
    if (fileType.includes('PDF')) return <FilePdfOutlined style={{ color: '#ff0000', fontSize: 20 }} />
    return <FileTextOutlined style={{ color: '#666', fontSize: 20 }} />
  }

  const formatFileSize = (bytes: number) => {
    if (bytes < 1024) return bytes + ' B'
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(2) + ' KB'
    return (bytes / (1024 * 1024)).toFixed(2) + ' MB'
  }

  const columns = [
    {
      title: '文档',
      dataIndex: 'title',
      key: 'title',
      render: (text: string, record: Document) => (
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          {getFileIcon(record.file_type)}
          <div style={{ flex: 1, minWidth: 0 }}>
            <div
              style={{ cursor: 'pointer', color: '#1890ff', marginBottom: 4 }}
              onClick={() => navigate(`/documents/${record.id}`)}
            >
              {highlightText(text, query)}
            </div>
            <div style={{ fontSize: 12, color: '#999' }}>{record.filename}</div>
            {record.summary && (
              <div style={{ fontSize: 12, color: '#666', marginTop: 4, lineHeight: 1.6 }}>
                {highlightText(record.summary.slice(0, 150) + (record.summary.length > 150 ? '...' : ''), query)}
              </div>
            )}
          </div>
        </div>
      )
    },
    {
      title: '类型',
      dataIndex: 'file_type',
      key: 'file_type',
      width: 100
    },
    {
      title: '大小',
      dataIndex: 'file_size',
      key: 'file_size',
      width: 100,
      render: (size: number) => formatFileSize(size)
    },
    {
      title: '类目',
      dataIndex: 'category',
      key: 'category',
      width: 120,
      render: (cat: string) => cat ? <Tag color="blue">{cat}</Tag> : '-'
    },
    {
      title: '关键词',
      dataIndex: 'keywords',
      key: 'keywords',
      width: 200,
      render: (keywords: string[]) => (
        <div>
          {keywords.slice(0, 3).map((kw, idx) => (
            <Tag key={idx} color="geekblue" className="tag-item">
              {highlightText(kw, query)}
            </Tag>
          ))}
          {keywords.length > 3 && <Tag className="tag-item">+{keywords.length - 3}</Tag>}
        </div>
      )
    },
    {
      title: '上传时间',
      dataIndex: 'upload_time',
      key: 'upload_time',
      width: 160,
      render: (time: string) => dayjs(time).format('YYYY-MM-DD HH:mm')
    },
    {
      title: '操作',
      key: 'actions',
      width: 120,
      render: (_: any, record: Document) => (
        <Space size="small">
          <Tooltip title="查看详情">
            <Button
              type="text"
              size="small"
              icon={<EyeOutlined />}
              onClick={() => navigate(`/documents/${record.id}`)}
            />
          </Tooltip>
          <Tooltip title="下载">
            <Button
              type="text"
              size="small"
              icon={<DownloadOutlined />}
              onClick={() => handleDownload(record)}
            />
          </Tooltip>
        </Space>
      )
    }
  ]

  return (
    <div>
      <Card style={{ marginBottom: 24 }}>
        <Space wrap style={{ width: '100%', justifyContent: 'center' }}>
          <Search
            placeholder="输入关键词搜索文档标题、内容、摘要..."
            allowClear
            enterButton={<SearchOutlined />}
            size="large"
            style={{ width: 500 }}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onSearch={() => handleSearch(1)}
          />
          <Select
            placeholder="限定类目"
            allowClear
            size="large"
            style={{ width: 160 }}
            value={selectedCategory}
            onChange={setSelectedCategory}
          >
            {categories.map(cat => (
              <Option key={cat.name} value={cat.name}>
                {cat.name}
              </Option>
            ))}
          </Select>
        </Space>
      </Card>

      {hasSearched ? (
        <Card>
          {total > 0 && (
            <div style={{ marginBottom: 16, color: '#666' }}>
              找到 <span style={{ color: '#1890ff', fontWeight: 'bold' }}>{total}</span> 条相关结果
            </div>
          )}
          <Table
            columns={columns}
            dataSource={documents}
            rowKey="id"
            loading={loading}
            pagination={{
              current: page,
              pageSize,
              total,
              onChange: handleSearch,
              showSizeChanger: false,
              showQuickJumper: true,
              showTotal: (total) => `共 ${total} 条结果`
            }}
            locale={{ emptyText: <Empty description="未找到相关文档" /> }}
          />
        </Card>
      ) : (
        <Card>
          <Empty description="请输入关键词开始搜索" />
        </Card>
      )}
    </div>
  )
}

export default DocumentSearch
