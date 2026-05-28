import React, { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Table,
  Button,
  Select,
  Space,
  Tag,
  message,
  Card,
  Empty,
  Popconfirm,
  Tooltip
} from 'antd'
import {
  EyeOutlined,
  DownloadOutlined,
  UnlockOutlined,
  DeleteOutlined,
  FileWordOutlined,
  FilePdfOutlined,
  FileTextOutlined
} from '@ant-design/icons'
import dayjs from 'dayjs'
import { documentApi, categoryApi } from '@/services/api'
import type { Document, Category } from '@/types'

const { Option } = Select

const Archive: React.FC = () => {
  const navigate = useNavigate()
  const [documents, setDocuments] = useState<Document[]>([])
  const [loading, setLoading] = useState(false)
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [pageSize] = useState(20)
  const [categories, setCategories] = useState<Category[]>([])
  const [selectedCategory, setSelectedCategory] = useState<string>()

  useEffect(() => {
    fetchCategories()
  }, [])

  useEffect(() => {
    fetchDocuments()
  }, [page, selectedCategory])

  const fetchCategories = async () => {
    try {
      const res = await categoryApi.list()
      setCategories(res.data)
    } catch (error) {
      console.error('获取类目失败:', error)
    }
  }

  const fetchDocuments = async () => {
    try {
      setLoading(true)
      const res = await documentApi.list({
        page,
        page_size: pageSize,
        category: selectedCategory,
        archived: true
      })
      setDocuments(res.data.items)
      setTotal(res.data.total)
    } catch (error) {
      console.error('获取归档文档失败:', error)
      message.error('获取归档文档失败')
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

  const handleUnarchive = async (id: number) => {
    try {
      await documentApi.unarchive(id)
      message.success('已取消归档')
      fetchDocuments()
    } catch (error) {
      console.error('取消归档失败:', error)
      message.error('取消归档失败')
    }
  }

  const handleDelete = async (id: number) => {
    try {
      await documentApi.delete(id)
      message.success('删除成功')
      fetchDocuments()
    } catch (error) {
      console.error('删除失败:', error)
      message.error('删除失败')
    }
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
      title: '文件',
      dataIndex: 'title',
      key: 'title',
      render: (text: string, record: Document) => (
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          {getFileIcon(record.file_type)}
          <div>
            <div
              style={{ cursor: 'pointer', color: '#1890ff' }}
              onClick={() => navigate(`/documents/${record.id}`)}
            >
              {text}
            </div>
            <div style={{ fontSize: 12, color: '#999' }}>{record.filename}</div>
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
      title: '归档时间',
      dataIndex: 'upload_time',
      key: 'upload_time',
      width: 180,
      render: (time: string) => dayjs(time).format('YYYY-MM-DD HH:mm')
    },
    {
      title: '操作',
      key: 'actions',
      width: 200,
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
          <Tooltip title="取消归档">
            <Button
              type="text"
              size="small"
              icon={<UnlockOutlined />}
              onClick={() => handleUnarchive(record.id)}
            />
          </Tooltip>
          <Popconfirm
            title="确定删除该文档？"
            onConfirm={() => handleDelete(record.id)}
            okText="确定"
            cancelText="取消"
          >
            <Button type="text" size="small" danger icon={<DeleteOutlined />} />
          </Popconfirm>
        </Space>
      )
    }
  ]

  return (
    <div>
      <Card style={{ marginBottom: 24 }}>
        <Space wrap style={{ width: '100%', justifyContent: 'space-between' }}>
          <div>
            <h3 style={{ margin: 0 }}>归档管理</h3>
            <p style={{ margin: 0, color: '#666', fontSize: 12 }}>
              已归档的文档将从主列表中隐藏，可在此处管理</p>
          </div>
          <Select
            placeholder="选择类目"
            allowClear
            style={{ width: 160 }}
            value={selectedCategory}
            onChange={(value) => {
              setSelectedCategory(value)
              setPage(1)
            }}
          >
            {categories.map(cat => (
              <Option key={cat.name} value={cat.name}>
                {cat.name}
              </Option>
            ))}
          </Select>
        </Space>
      </Card>

      <Table
        columns={columns}
        dataSource={documents}
        rowKey="id"
        loading={loading}
        pagination={{
          current: page,
          pageSize,
          total,
          onChange: setPage,
          showSizeChanger: false,
          showQuickJumper: true,
          showTotal: (total) => `共 ${total} 条记录`
        }}
        locale={{ emptyText: <Empty description="暂无归档文档" /> }}
      />
    </div>
  )
}

export default Archive
