import React, { useState, useEffect } from 'react'
import {
  Card,
  Table,
  Button,
  Modal,
  Form,
  Input,
  Select,
  Switch,
  Space,
  message,
  Popconfirm,
  Tag,
  Tabs,
  InputNumber
} from 'antd'
import {
  PlusOutlined,
  DeleteOutlined,
  CheckCircleOutlined,
  CloseCircleOutlined
} from '@ant-design/icons'
import { customRuleApi, customTagApi, categoryApi } from '@/services/api'
import type { CustomCategoryRule, CustomTagWord, Category } from '@/types'

const { Option } = Select

const LexiconManagement: React.FC = () => {
  const [rules, setRules] = useState<CustomCategoryRule[]>([])
  const [tagWords, setTagWords] = useState<CustomTagWord[]>([])
  const [categories, setCategories] = useState<Category[]>([])
  const [loading, setLoading] = useState(false)
  const [ruleModalVisible, setRuleModalVisible] = useState(false)
  const [tagModalVisible, setTagModalVisible] = useState(false)
  const [ruleForm] = Form.useForm()
  const [tagForm] = Form.useForm()
  const [showDisabled, setShowDisabled] = useState(false)

  useEffect(() => {
    fetchData()
  }, [showDisabled])

  const fetchData = async () => {
    try {
      setLoading(true)
      const [rulesRes, tagsRes, catsRes] = await Promise.all([
        customRuleApi.listRules(undefined, !showDisabled),
        customTagApi.listWords(undefined, !showDisabled),
        categoryApi.list()
      ])
      setRules(rulesRes.data)
      setTagWords(tagsRes.data)
      setCategories(catsRes.data)
    } catch (error) {
      console.error('获取数据失败:', error)
      message.error('获取数据失败')
    } finally {
      setLoading(false)
    }
  }

  const handleCreateRule = async (values: any) => {
    try {
      await customRuleApi.createRule(values)
      message.success('分类规则创建成功')
      setRuleModalVisible(false)
      ruleForm.resetFields()
      fetchData()
    } catch (error: any) {
      message.error(error.response?.data?.detail || '创建失败')
    }
  }

  const handleToggleRule = async (id: number) => {
    try {
      await customRuleApi.toggleRule(id)
      message.success('规则状态已更新')
      fetchData()
    } catch (error) {
      message.error('操作失败')
    }
  }

  const handleDeleteRule = async (id: number) => {
    try {
      await customRuleApi.deleteRule(id)
      message.success('规则已删除')
      fetchData()
    } catch (error) {
      message.error('删除失败')
    }
  }

  const handleCreateTag = async (values: any) => {
    try {
      await customTagApi.createWord(values)
      message.success('标签词创建成功')
      setTagModalVisible(false)
      tagForm.resetFields()
      fetchData()
    } catch (error: any) {
      message.error(error.response?.data?.detail || '创建失败')
    }
  }

  const handleToggleTag = async (id: number) => {
    try {
      await customTagApi.toggleWord(id)
      message.success('标签状态已更新')
      fetchData()
    } catch (error) {
      message.error('操作失败')
    }
  }

  const handleDeleteTag = async (id: number) => {
    try {
      await customTagApi.deleteWord(id)
      message.success('标签词已删除')
      fetchData()
    } catch (error) {
      message.error('删除失败')
    }
  }

  const ruleColumns = [
    {
      title: '类目',
      dataIndex: 'category',
      key: 'category',
      width: 150,
      render: (cat: string) => <Tag color="blue">{cat}</Tag>
    },
    {
      title: '关键词',
      dataIndex: 'keyword',
      key: 'keyword',
      render: (text: string) => <code style={{ background: '#f5f5f5', padding: '2px 8px', borderRadius: 4 }}>{text}</code>
    },
    {
      title: '权重',
      dataIndex: 'weight',
      key: 'weight',
      width: 100,
      render: (w: number) => (
        <Tag color={w >= 2.5 ? 'red' : w >= 2.0 ? 'orange' : 'green'}>{w}</Tag>
      )
    },
    {
      title: '状态',
      dataIndex: 'is_enabled',
      key: 'is_enabled',
      width: 100,
      render: (enabled: boolean) => enabled ? (
        <span style={{ color: '#52c41a' }}><CheckCircleOutlined /> 启用</span>
      ) : (
        <span style={{ color: '#999' }}><CloseCircleOutlined /> 禁用</span>
      )
    },
    {
      title: '操作',
      key: 'actions',
      width: 150,
      render: (_: any, record: CustomCategoryRule) => (
        <Space>
          <Button
            size="small"
            type={record.is_enabled ? 'default' : 'primary'}
            onClick={() => handleToggleRule(record.id)}
          >
            {record.is_enabled ? '禁用' : '启用'}
          </Button>
          <Popconfirm
            title="确定删除该规则？"
            onConfirm={() => handleDeleteRule(record.id)}
            okText="确定"
            cancelText="取消"
          >
            <Button size="small" danger icon={<DeleteOutlined />} />
          </Popconfirm>
        </Space>
      )
    }
  ]

  const tagColumns = [
    {
      title: '标签词',
      dataIndex: 'word',
      key: 'word',
      render: (text: string) => <code style={{ background: '#f5f5f5', padding: '2px 8px', borderRadius: 4 }}>{text}</code>
    },
    {
      title: '关联类目',
      dataIndex: 'category',
      key: 'category',
      width: 150,
      render: (cat: string) => cat ? <Tag color="geekblue">{cat}</Tag> : '-'
    },
    {
      title: '权重',
      dataIndex: 'weight',
      key: 'weight',
      width: 100,
      render: (w: number) => (
        <Tag color={w >= 2.0 ? 'purple' : 'cyan'}>{w}</Tag>
      )
    },
    {
      title: '状态',
      dataIndex: 'is_enabled',
      key: 'is_enabled',
      width: 100,
      render: (enabled: boolean) => enabled ? (
        <span style={{ color: '#52c41a' }}><CheckCircleOutlined /> 启用</span>
      ) : (
        <span style={{ color: '#999' }}><CloseCircleOutlined /> 禁用</span>
      )
    },
    {
      title: '操作',
      key: 'actions',
      width: 150,
      render: (_: any, record: CustomTagWord) => (
        <Space>
          <Button
            size="small"
            type={record.is_enabled ? 'default' : 'primary'}
            onClick={() => handleToggleTag(record.id)}
          >
            {record.is_enabled ? '禁用' : '启用'}
          </Button>
          <Popconfirm
            title="确定删除该标签词？"
            onConfirm={() => handleDeleteTag(record.id)}
            okText="确定"
            cancelText="取消"
          >
            <Button size="small" danger icon={<DeleteOutlined />} />
          </Popconfirm>
        </Space>
      )
    }
  ]

  const tabItems = [
    {
      key: 'rules',
      label: '分类规则',
      children: (
        <div>
          <div style={{ marginBottom: 16, display: 'flex', justifyContent: 'space-between' }}>
            <Space>
              <span>显示禁用项:</span>
              <Switch checked={showDisabled} onChange={setShowDisabled} />
            </Space>
            <Button type="primary" icon={<PlusOutlined />} onClick={() => setRuleModalVisible(true)}>
              添加规则
            </Button>
          </div>
          <Table
            columns={ruleColumns}
            dataSource={rules}
            rowKey="id"
            loading={loading}
            pagination={{ pageSize: 10, showSizeChanger: false }}
          />
        </div>
      )
    },
    {
      key: 'tags',
      label: '标签词库',
      children: (
        <div>
          <div style={{ marginBottom: 16, display: 'flex', justifyContent: 'space-between' }}>
            <Space>
              <span>显示禁用项:</span>
              <Switch checked={showDisabled} onChange={setShowDisabled} />
            </Space>
            <Button type="primary" icon={<PlusOutlined />} onClick={() => setTagModalVisible(true)}>
              添加标签词
            </Button>
          </div>
          <Table
            columns={tagColumns}
            dataSource={tagWords}
            rowKey="id"
            loading={loading}
            pagination={{ pageSize: 10, showSizeChanger: false }}
          />
        </div>
      )
    }
  ]

  return (
    <div>
      <Card title="词库管理" extra={<span style={{ color: '#666' }}>自定义分类规则和标签词库，适配企业专属业务</span>}>
        <Tabs items={tabItems} defaultActiveKey="rules" />
      </Card>

      <Modal
        title="添加分类规则"
        open={ruleModalVisible}
        onCancel={() => setRuleModalVisible(false)}
        footer={null}
      >
        <Form form={ruleForm} layout="vertical" onFinish={handleCreateRule}>
          <Form.Item
            name="category"
            label="选择类目"
            rules={[{ required: true, message: '请选择类目' }]}
          >
            <Select placeholder="请选择类目">
              {categories.map(cat => (
                <Option key={cat.name} value={cat.name}>{cat.name}</Option>
              ))}
            </Select>
          </Form.Item>
          <Form.Item
            name="keyword"
            label="关键词"
            rules={[{ required: true, message: '请输入关键词' }]}
          >
            <Input placeholder="输入触发分类的关键词" />
          </Form.Item>
          <Form.Item
            name="weight"
            label="权重"
            rules={[{ required: true, message: '请输入权重' }]}
            initialValue={2.0}
          >
            <InputNumber min={0.5} max={5.0} step={0.5} style={{ width: '100%' }} />
          </Form.Item>
          <Form.Item style={{ marginBottom: 0, textAlign: 'right' }}>
            <Space>
              <Button onClick={() => setRuleModalVisible(false)}>取消</Button>
              <Button type="primary" htmlType="submit">确定</Button>
            </Space>
          </Form.Item>
        </Form>
      </Modal>

      <Modal
        title="添加标签词"
        open={tagModalVisible}
        onCancel={() => setTagModalVisible(false)}
        footer={null}
      >
        <Form form={tagForm} layout="vertical" onFinish={handleCreateTag}>
          <Form.Item
            name="word"
            label="标签词"
            rules={[{ required: true, message: '请输入标签词' }]}
          >
            <Input placeholder="输入自定义标签词" />
          </Form.Item>
          <Form.Item name="category" label="关联类目（可选）">
            <Select placeholder="选择关联的类目">
              {categories.map(cat => (
                <Option key={cat.name} value={cat.name}>{cat.name}</Option>
              ))}
            </Select>
          </Form.Item>
          <Form.Item
            name="weight"
            label="权重"
            rules={[{ required: true, message: '请输入权重' }]}
            initialValue={1.0}
          >
            <InputNumber min={0.5} max={3.0} step={0.5} style={{ width: '100%' }} />
          </Form.Item>
          <Form.Item style={{ marginBottom: 0, textAlign: 'right' }}>
            <Space>
              <Button onClick={() => setTagModalVisible(false)}>取消</Button>
              <Button type="primary" htmlType="submit">确定</Button>
            </Space>
          </Form.Item>
        </Form>
      </Modal>
    </div>
  )
}

export default LexiconManagement
