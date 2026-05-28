import React, { useState, useEffect, useRef } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import {
  Table,
  Button,
  Input,
  Select,
  Space,
  Tag,
  Modal,
  message,
  Upload,
  Progress,
  Card,
  Empty,
  Popconfirm,
  Tooltip
} from 'antd'
import {
  UploadOutlined,
  SearchOutlined,
  EyeOutlined,
  DownloadOutlined,
  InboxOutlined,
  DeleteOutlined,
  FileWordOutlined,
  FilePdfOutlined,
  FileTextOutlined
} from '@ant-design/icons'
import type { UploadFile, UploadProps } from 'antd/es/upload/interface'
import dayjs from 'dayjs'
import { documentApi, categoryApi } from '@/services/api'
import type { Document, Category } from '@/types'

const { Search } = Input
const { Option } = Select
const { Dragger } = Upload

const DocumentList: React.FC = () => {
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const [documents, setDocuments] = useState<Document[]>([])
  const [loading, setLoading] = useState(false)
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [pageSize] = useState(20)
  const [categories, setCategories] = useState<Category[]>([])
  const [selectedCategory, setSelectedCategory] = useState<string>()
  const [searchText, setSearchText] = useState('')
  const [uploadModalVisible, setUploadModalVisible] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [uploadProgress, setUploadProgress] = useState(0)
  const fileInputRef = useRef<HTMLInputElement>(null)

  const tab = searchParams.get('tab')

  useEffect(() => {
    if (tab === 'upload') {
      setUploadModalVisible(true)
    }
  }, [tab])

  useEffect(() => {
    fetchCategories()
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
        archived: false
      })
      setDocuments(res.data.items)
      setTotal(res.data.total)
    } catch (error) {
      console.error('获取文档列表失败:', error)
      message.error('获取文档列表失败')
    } finally {
      setLoading(false)
    }
  }

  const handleSearch = async (value: string) => {
    if (!value.trim()) {
      fetchDocuments()
      return
    }
    try {
      setLoading(true)
      const res = await documentApi.search({
        query: value,
        archived: false
      }, { page: 1, page_size: 100 })
      setDocuments(res.data.items)
      setTotal(res.data.total)
    } catch (error) {
      console.error('搜索失败:', error)
      message.error('搜索失败')
    } finally {
      setLoading(false)
    }
  }

  const handleUpload = async (files: FileList | null) => {
    if (!files || files.length === 0) return

    setUploading(true)
    setUploadProgress(0)

    try {
      const fileArray = Array.from(files)
      const res = await documentApi.uploadBatch(fileArray)
      setUploadProgress(100)
      message.success(`上传成功: ${res.data.success} 个, 失败: ${res.data.failed} 个`)
      setUploadModalVisible(false)
      fetchDocuments()
    } catch (error: any) {
      console.error('上传失败:', error)
      message.error(error.response?.data?.detail || '上传失败')
    } finally {
      setUploading(false)
      setUploadProgress(0)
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

  const handleArchive = async (id: number) => {
    try {
      await documentApi.archive(id)
      message.success('归档成功')
      fetchDocuments()
    } catch (error) {
      console.error('归档失败:', error)
      message.error('归档失败')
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
      title: '标签',
      dataIndex: 'tags',
      key: 'tags',
      width: 200,
      render: (tags: string[]) => (
        <div>
          {tags.slice(0, 3).map((tag, idx) => (
            <Tag key={idx} className="tag-item">{tag}</Tag>
          ))}
          {tags.length > 3 && <Tag className="tag-item">+{tags.length - 3}</Tag>}
        </div>
      )
    },
    {
      title: '上传时间',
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
          <Tooltip title="归档">
            <Button
              type="text"
              size="small"
              icon={<InboxOutlined />}
              onClick={() => handleArchive(record.id)}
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

  const uploadProps: UploadProps = {
    multiple: true,
    accept: '.doc,.docx,.pdf,.txt',
    showUploadList: false,
    beforeUpload: () => false,
    onChange: (info) => {
      handleUpload(info.fileList.map(f => f.originFileObj as File) as any)
    }
  }

  return (
    <div>
      <Card style={{ marginBottom: 24 }}>
        <Space wrap style={{ width: '100%', justifyContent: 'space-between' }}>
          <Space wrap>
            <Search
              placeholder="搜索文档标题、内容..."
              allowClear
              enterButton={<SearchOutlined />}
              size="large"
              style={{ width: 400 }}
              onSearch={handleSearch}
              onChange={(e) => setSearchText(e.target.value)}
            />
            <Select
              placeholder="选择类目"
              allowClear
              size="large"
              style={{ width: 160 }}
              value={selectedCategory}
              onChange={(value) => {
                setSelectedCategory(value)
                setPage(1)
              }}
            >
              {categories.map(cat => (
                <Option key={cat.name} value={cat.name}>
                  {cat.name} ({cat.count})
                </Option>
              ))}
            </Select>
          </Space>
          <Button
            type="primary"
            size="large"
            icon={<UploadOutlined />}
            onClick={() => setUploadModalVisible(true)}
          >
            上传文档
          </Button>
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
        locale={{ emptyText: <Empty description="暂无文档，点击上方按钮上传" /> }}
      />

      <Modal
        title="批量上传文档"
        open={uploadModalVisible}
        onCancel={() => setUploadModalVisible(false)}
        footer={null}
        width={600}
      >
        <div style={{ padding: '20px 0' }}>
          <Dragger {...uploadProps} disabled={uploading}>
            <p className="ant-upload-drag-icon">
              <InboxOutlined style={{ fontSize: 48, color: '#1890ff' }} />
            </p>
            <p className="ant-upload-text">点击或拖拽文件到此区域上传</p>
            <p className="ant-upload-hint">
              支持批量上传 .doc, .docx, .pdf, .txt 格式文件，单文件最大 50MB
            </p>
          </Dragger>
          {uploading && (
            <div style={{ marginTop: 20 }}>
              <Progress percent={uploadProgress} status="active" />
              <p style={{ textAlign: 'center', marginTop: 8, color: '#666' }}>
                正在上传并智能处理中，请稍候...
              </p>
            </div>
          )}
        </div>
      </Modal>
    </div>
  )
}

export default DocumentList
