import React, { useState, useEffect } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import {
  Card,
  Descriptions,
  Tag,
  Button,
  Space,
  Spin,
  message,
  Modal,
  Input,
  Select,
  Empty,
  Tooltip,
  Popconfirm,
  Tabs,
  List,
  Alert,
  Radio
} from 'antd'
import {
  ArrowLeftOutlined,
  DownloadOutlined,
  EditOutlined,
  InboxOutlined,
  UnlockOutlined,
  DeleteOutlined,
  FileWordOutlined,
  FilePdfOutlined,
  FileTextOutlined,
  LinkOutlined,
  PaperClipOutlined,
  FileSearchOutlined,
  GlobalOutlined,
  MailOutlined,
  PhoneOutlined,
  FileOutlined
} from '@ant-design/icons'
import dayjs from 'dayjs'
import { documentApi, categoryApi } from '@/services/api'
import type { Document, Category, DocumentLink, DocumentAttachment } from '@/types'

const { TextArea } = Input
const { Option } = Select

const DocumentDetail: React.FC = () => {
  const navigate = useNavigate()
  const { id } = useParams<{ id: string }>()
  const [doc, setDoc] = useState<Document | null>(null)
  const [content, setContent] = useState('')
  const [loading, setLoading] = useState(true)
  const [editModalVisible, setEditModalVisible] = useState(false)
  const [summaryModalVisible, setSummaryModalVisible] = useState(false)
  const [editTitle, setEditTitle] = useState('')
  const [editCategory, setEditCategory] = useState('')
  const [editTags, setEditTags] = useState<string[]>([])
  const [categories, setCategories] = useState<Category[]>([])
  const [links, setLinks] = useState<DocumentLink[]>([])
  const [attachments, setAttachments] = useState<DocumentAttachment[]>([])
  const [summaryStyle, setSummaryStyle] = useState<'title' | 'balanced' | 'detailed'>('balanced')
  const [generatingSummary, setGeneratingSummary] = useState(false)
  const [relationsLoading, setRelationsLoading] = useState(false)

  useEffect(() => {
    fetchData()
    fetchCategories()
    fetchRelations()
  }, [id])

  const fetchData = async () => {
    if (!id) return
    try {
      setLoading(true)
      const [docRes, contentRes] = await Promise.all([
        documentApi.get(parseInt(id)),
        documentApi.getContent(parseInt(id))
      ])
      setDoc(docRes.data)
      setContent(contentRes.data.content)
      setEditTitle(docRes.data.title)
      setEditCategory(docRes.data.category || '')
      setEditTags(docRes.data.tags || [])
    } catch (error) {
      console.error('获取文档详情失败:', error)
      message.error('获取文档详情失败')
    } finally {
      setLoading(false)
    }
  }

  const fetchRelations = async () => {
    if (!id) return
    try {
      setRelationsLoading(true)
      const res = await documentApi.getRelations(parseInt(id))
      setLinks(res.data.links || [])
      setAttachments(res.data.attachments || [])
    } catch (error) {
      console.error('获取关联信息失败:', error)
    } finally {
      setRelationsLoading(false)
    }
  }

  const handleGenerateSummary = async () => {
    if (!doc) return
    try {
      setGeneratingSummary(true)
      const res = await documentApi.generateSummary(String(doc.id), {
        style: summaryStyle,
        max_length: summaryStyle === 'title' ? 50 : summaryStyle === 'balanced' ? 200 : 500
      })
      setDoc({ ...doc, summary: res.data.summary })
      message.success('摘要生成成功')
      setSummaryModalVisible(false)
    } catch (error: any) {
      console.error('生成摘要失败:', error)
      message.error(error.response?.data?.detail || '生成摘要失败')
    } finally {
      setGeneratingSummary(false)
    }
  }

  const fetchCategories = async () => {
    try {
      const res = await categoryApi.list()
      setCategories(res.data)
    } catch (error) {
      console.error('获取类目失败:', error)
    }
  }

  const handleDownload = async () => {
    if (!doc) return
    try {
      const res = await documentApi.download(doc.id)
      const url = window.URL.createObjectURL(new Blob([res.data]))
      const a = document.createElement('a')
      a.href = url
      a.download = doc.filename
      document.body.appendChild(a)
      a.click()
      document.body.removeChild(a)
      window.URL.revokeObjectURL(url)
    } catch (error) {
      console.error('下载失败:', error)
      message.error('下载失败')
    }
  }

  const handleArchive = async () => {
    if (!doc) return
    try {
      if (doc.archived) {
        await documentApi.unarchive(doc.id)
        message.success('已取消归档')
      } else {
        await documentApi.archive(doc.id)
        message.success('已归档')
      }
      fetchData()
    } catch (error) {
      console.error('操作失败:', error)
      message.error('操作失败')
    }
  }

  const handleDelete = async () => {
    if (!doc) return
    try {
      await documentApi.delete(doc.id)
      message.success('删除成功')
      navigate('/documents')
    } catch (error) {
      console.error('删除失败:', error)
      message.error('删除失败')
    }
  }

  const handleSave = async () => {
    if (!doc) return
    try {
      await documentApi.update(doc.id, {
        title: editTitle,
        category: editCategory,
        tags: editTags
      })
      message.success('保存成功')
      setEditModalVisible(false)
      fetchData()
    } catch (error) {
      console.error('保存失败:', error)
      message.error('保存失败')
    }
  }

  const getFileIcon = (fileType: string) => {
    if (fileType.includes('Word')) return <FileWordOutlined style={{ color: '#2b579a', fontSize: 32 }} />
    if (fileType.includes('PDF')) return <FilePdfOutlined style={{ color: '#ff0000', fontSize: 32 }} />
    return <FileTextOutlined style={{ color: '#666', fontSize: 32 }} />
  }

  const formatFileSize = (bytes: number) => {
    if (bytes < 1024) return bytes + ' B'
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(2) + ' KB'
    return (bytes / (1024 * 1024)).toFixed(2) + ' MB'
  }

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: '60px 0' }}>
        <Spin size="large" />
      </div>
    )
  }

  if (!doc) {
    return <Empty description="文档不存在" />
  }

  return (
    <div>
      <div style={{ marginBottom: 24 }}>
        <Button
          icon={<ArrowLeftOutlined />}
          onClick={() => navigate(-1)}
          style={{ marginBottom: 16 }}
        >
          返回
        </Button>
        <Card>
          <div style={{ display: 'flex', alignItems: 'center', gap: 20 }}>
            <div className="file-icon">{getFileIcon(doc.file_type)}</div>
            <div style={{ flex: 1 }}>
              <h1 style={{ margin: 0, marginBottom: 8, fontSize: 24 }}>{doc.title}</h1>
              <div style={{ color: '#666', marginBottom: 12 }}>
                <span style={{ marginRight: 20 }}>文件名: {doc.filename}</span>
                <span style={{ marginRight: 20 }}>类型: {doc.file_type}</span>
                <span>大小: {formatFileSize(doc.file_size)}</span>
              </div>
              <Space>
                {doc.category && <Tag color="blue">{doc.category}</Tag>}
                {doc.tags?.map((tag, idx) => (
                  <Tag key={idx} color="geekblue">{tag}</Tag>
                ))}
              </Space>
            </div>
            <div>
              <Space>
                <Tooltip title="下载">
                  <Button icon={<DownloadOutlined />} onClick={handleDownload} />
                </Tooltip>
                <Tooltip title="生成摘要">
                  <Button icon={<FileSearchOutlined />} onClick={() => setSummaryModalVisible(true)} />
                </Tooltip>
                <Tooltip title="编辑">
                  <Button icon={<EditOutlined />} onClick={() => setEditModalVisible(true)} />
                </Tooltip>
                <Tooltip title={doc.archived ? '取消归档' : '归档'}>
                  <Button
                    icon={doc.archived ? <UnlockOutlined /> : <InboxOutlined />}
                    onClick={handleArchive}
                  />
                </Tooltip>
                <Popconfirm
                  title="确定删除该文档？"
                  onConfirm={handleDelete}
                  okText="确定"
                  cancelText="取消"
                >
                  <Button danger icon={<DeleteOutlined />} />
                </Popconfirm>
              </Space>
            </div>
          </div>
        </Card>
      </div>

      <Card title="基本信息" style={{ marginBottom: 24 }}>
        <Descriptions column={2}>
          <Descriptions.Item label="上传时间">
            {dayjs(doc.upload_time).format('YYYY-MM-DD HH:mm:ss')}
          </Descriptions.Item>
          <Descriptions.Item label="处理时间">
            {doc.process_time ? dayjs(doc.process_time).format('YYYY-MM-DD HH:mm:ss') : '-'}
          </Descriptions.Item>
          <Descriptions.Item label="状态">
            {doc.archived ? <Tag color="orange">已归档</Tag> : <Tag color="green">正常</Tag>}
          </Descriptions.Item>
          <Descriptions.Item label="文档ID">{doc.id}</Descriptions.Item>
        </Descriptions>
      </Card>

      {doc.summary && (
        <Card title="文档摘要" style={{ marginBottom: 24 }}>
          <p style={{ lineHeight: 1.8, margin: 0 }}>{doc.summary}</p>
        </Card>
      )}

      {doc.keywords?.length > 0 && (
        <Card title="关键词" style={{ marginBottom: 24 }}>
          <div>
            {doc.keywords.map((kw, idx) => (
              <Tag key={idx} color="blue" style={{ margin: 4 }}>{kw}</Tag>
            ))}
          </div>
        </Card>
      )}

      {(links.length > 0 || attachments.length > 0) && (
        <Card
          title={
            <Space>
              <LinkOutlined />
              <span>关联信息</span>
              <Tag color="blue">{links.length + attachments.length} 项</Tag>
            </Space>
          }
          style={{ marginBottom: 24 }}
        >
          <Tabs
            items={[
              {
                key: 'links',
                label: <span><GlobalOutlined /> 链接 ({links.length})</span>,
                children: links.length > 0 ? (
                  <List
                    dataSource={links}
                    renderItem={(link) => (
                      <List.Item>
                        <List.Item.Meta
                          avatar={
                            link.link_type === 'external_url' ? <GlobalOutlined style={{ color: '#1890ff' }} /> :
                            link.link_type === 'email' ? <MailOutlined style={{ color: '#52c41a' }} /> :
                            link.link_type === 'phone' ? <PhoneOutlined style={{ color: '#fa8c16' }} /> :
                            <FileOutlined style={{ color: '#722ed1' }} />
                          }
                          title={
                            <a href={link.link_type === 'external_url' ? link.url : undefined} target="_blank" rel="noopener noreferrer">
                              {link.text || link.url}
                            </a>
                          }
                          description={
                            <Space>
                              <Tag>{link.link_type}</Tag>
                              {link.location != null && <span style={{ color: '#999' }}>位置: 第{link.location}段</span>}
                            </Space>
                          }
                        />
                      </List.Item>
                    )}
                  />
                ) : (
                  <Empty description="暂无链接" image={Empty.PRESENTED_IMAGE_SIMPLE} />
                )
              },
              {
                key: 'attachments',
                label: <span><PaperClipOutlined /> 附件引用 ({attachments.length})</span>,
                children: attachments.length > 0 ? (
                  <List
                    dataSource={attachments}
                    renderItem={(att) => (
                      <List.Item>
                        <List.Item.Meta
                          avatar={<PaperClipOutlined style={{ color: '#fa8c16' }} />}
                          title={att.filename}
                          description={
                            <Space>
                              {att.file_type && <Tag color="orange">{att.file_type}</Tag>}
                              {att.location != null && <span style={{ color: '#999' }}>位置: 第{att.location}段</span>}
                            </Space>
                          }
                        />
                      </List.Item>
                    )}
                  />
                ) : (
                  <Empty description="暂无附件引用" image={Empty.PRESENTED_IMAGE_SIMPLE} />
                )
              }
            ]}
          />
        </Card>
      )}

      <Card title="文档内容">
        {content ? (
          <div className="content-preview">{content}</div>
        ) : (
          <Empty description="无内容预览" />
        )}
      </Card>

      <Modal
        title="生成文档摘要"
        open={summaryModalVisible}
        onOk={handleGenerateSummary}
        onCancel={() => setSummaryModalVisible(false)}
        okText={generatingSummary ? '生成中...' : '生成'}
        cancelText="取消"
        confirmLoading={generatingSummary}
        width={500}
      >
        <div style={{ padding: '20px 0' }}>
          <Alert
            message="提示"
            description={doc?.summary ? '将覆盖已有的文档摘要' : '为当前文档生成智能摘要'}
            type="info"
            showIcon
            style={{ marginBottom: 20 }}
          />
          <div>
            <label style={{ display: 'block', marginBottom: 12, fontWeight: 500 }}>摘要风格</label>
            <Radio.Group
              value={summaryStyle}
              onChange={(e) => setSummaryStyle(e.target.value)}
              style={{ width: '100%' }}
            >
              <Space direction="vertical" style={{ width: '100%' }}>
                <Radio value="title">
                  <strong>标题式</strong> - 简短精炼，约50字
                </Radio>
                <Radio value="balanced">
                  <strong>平衡式</strong> - 兼顾详略，约200字
                </Radio>
                <Radio value="detailed">
                  <strong>详细式</strong> - 内容丰富，约500字
                </Radio>
              </Space>
            </Radio.Group>
          </div>
        </div>
      </Modal>

      <Modal
        title="编辑文档"
        open={editModalVisible}
        onOk={handleSave}
        onCancel={() => setEditModalVisible(false)}
        okText="保存"
        cancelText="取消"
        width={600}
      >
        <div style={{ padding: '20px 0' }}>
          <div style={{ marginBottom: 16 }}>
            <label style={{ display: 'block', marginBottom: 8, fontWeight: 500 }}>标题</label>
            <Input
              value={editTitle}
              onChange={(e) => setEditTitle(e.target.value)}
              placeholder="请输入标题"
            />
          </div>
          <div style={{ marginBottom: 16 }}>
            <label style={{ display: 'block', marginBottom: 8, fontWeight: 500 }}>类目</label>
            <Select
              style={{ width: '100%' }}
              value={editCategory}
              onChange={setEditCategory}
              placeholder="选择类目"
            >
              {categories.map(cat => (
                <Option key={cat.name} value={cat.name}>{cat.name}</Option>
              ))}
            </Select>
          </div>
          <div>
            <label style={{ display: 'block', marginBottom: 8, fontWeight: 500 }}>标签</label>
            <Select
              mode="tags"
              style={{ width: '100%' }}
              value={editTags}
              onChange={setEditTags}
              placeholder="输入标签后按回车"
            />
          </div>
        </div>
      </Modal>
    </div>
  )
}

export default DocumentDetail
