import React, { useState, useEffect } from 'react'
import { Row, Col, Statistic, Card, Progress, Tag, Empty, Spin } from 'antd'
import {
  FileTextOutlined,
  FolderOpenOutlined,
  TagsOutlined,
  InboxOutlined
} from '@ant-design/icons'
import { statsApi, keywordApi } from '@/services/api'
import type { Stats, Keyword } from '@/types'

const Dashboard: React.FC = () => {
  const [stats, setStats] = useState<Stats | null>(null)
  const [keywords, setKeywords] = useState<Keyword[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetchData()
  }, [])

  const fetchData = async () => {
    try {
      setLoading(true)
      const [statsRes, keywordsRes] = await Promise.all([
        statsApi.get(),
        keywordApi.list(30)
      ])
      setStats(statsRes.data)
      setKeywords(keywordsRes.data)
    } catch (error) {
      console.error('获取数据失败:', error)
    } finally {
      setLoading(false)
    }
  }

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: '60px 0' }}>
        <Spin size="large" />
      </div>
    )
  }

  const maxCount = stats?.category_distribution?.length
    ? Math.max(...stats.category_distribution.map(c => c.count), 1)
    : 1

  return (
    <div>
      <Row gutter={[24, 24]} style={{ marginBottom: 24 }}>
        <Col xs={24} sm={12} md={6}>
          <Card className="stat-card">
            <Statistic
              title="文档总数"
              value={stats?.total_documents || 0}
              prefix={<FileTextOutlined />}
              valueStyle={{ color: '#1890ff' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} md={6}>
          <Card className="stat-card">
            <Statistic
              title="活跃文档"
              value={stats?.active_documents || 0}
              prefix={<FolderOpenOutlined />}
              valueStyle={{ color: '#52c41a' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} md={6}>
          <Card className="stat-card">
            <Statistic
              title="已归档"
              value={stats?.archived_documents || 0}
              prefix={<InboxOutlined />}
              valueStyle={{ color: '#faad14' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} md={6}>
          <Card className="stat-card">
            <Statistic
              title="标签总数"
              value={stats?.total_tags || 0}
              prefix={<TagsOutlined />}
              valueStyle={{ color: '#722ed1' }}
            />
          </Card>
        </Col>
      </Row>

      <Row gutter={24}>
        <Col xs={24} lg={14}>
          <Card title="类目分布" style={{ marginBottom: 24 }}>
            {stats?.category_distribution?.length ? (
              <div className="category-distribution">
                {stats.category_distribution
                  .filter(c => c.count > 0)
                  .sort((a, b) => b.count - a.count)
                  .map(category => (
                    <div key={category.name} className="category-bar">
                      <span className="category-name">{category.name}</span>
                      <div className="category-progress">
                        <Progress
                          percent={(category.count / maxCount) * 100}
                          showInfo={false}
                          size="small"
                          strokeColor="#1890ff"
                        />
                      </div>
                      <span className="category-count">{category.count}</span>
                    </div>
                  ))}
              </div>
            ) : (
              <Empty description="暂无数据" />
            )}
          </Card>
        </Col>

        <Col xs={24} lg={10}>
          <Card title="热门关键词">
            {keywords.length ? (
              <div className="keyword-cloud">
                {keywords.map(kw => (
                  <span
                    key={kw.id}
                    className="keyword-item"
                    title={`出现 ${kw.frequency} 次`}
                    style={{
                      fontSize: `${12 + Math.min(kw.frequency * 2, 12)}px`,
                      opacity: 0.6 + Math.min(kw.frequency * 0.1, 0.4)
                    }}
                  >
                    {kw.keyword}
                  </span>
                ))}
              </div>
            ) : (
              <Empty description="暂无关键词" />
            )}
          </Card>
        </Col>
      </Row>
    </div>
  )
}

export default Dashboard
