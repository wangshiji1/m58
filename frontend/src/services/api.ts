import axios from 'axios'
import type {
  Document,
  DocumentListResponse,
  Category,
  Tag,
  Keyword,
  Stats,
  SearchQuery,
  BatchUploadResponse,
  CustomCategoryRule,
  CustomTagWord,
  DocumentRelations,
  StructuredSummary
} from '@/types'

const api = axios.create({
  baseURL: '/api',
  timeout: 120000
})

export const documentApi = {
  upload: (file: File) => {
    const formData = new FormData()
    formData.append('file', file)
    return api.post<Document>('/documents/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
  },

  uploadBatch: (files: File[]) => {
    const formData = new FormData()
    files.forEach(file => formData.append('files', file))
    return api.post<BatchUploadResponse>('/documents/upload/batch', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
  },

  list: (params?: {
    page?: number
    page_size?: number
    category?: string
    archived?: boolean
    tag?: string
  }) => api.get<DocumentListResponse>('/documents', { params }),

  get: (id: number) => api.get<Document>(`/documents/${id}`),

  getContent: (id: number) => api.get<{ content: string }>(`/documents/${id}/content`),

  download: (id: number) => api.get(`/documents/${id}/download`, { responseType: 'blob' }),

  archive: (id: number) => api.put(`/documents/${id}/archive`),

  unarchive: (id: number) => api.put(`/documents/${id}/unarchive`),

  update: (id: number, data: { title?: string; category?: string; tags?: string[] }) =>
    api.put(`/documents/${id}`, data),

  delete: (id: number) => api.delete(`/documents/${id}`),

  search: (query: SearchQuery, params?: { page?: number; page_size?: number }) =>
    api.post<DocumentListResponse>('/documents/search', query, { params }),

  getRelations: (id: number) => api.get<DocumentRelations>(`/documents/${id}/relations`),

  generateSummary: (docId: string, options: { style: string; max_length: number }, title?: string) =>
    api.post<{ summary: string }>('/summary/generate', { content: docId, max_length: options.max_length, style: options.style }, { params: { title } }),

  generateStructuredSummary: (content: string, title?: string) =>
    api.post<StructuredSummary>('/summary/structured', { content, title })
}

export const categoryApi = {
  list: () => api.get<Category[]>('/categories')
}

export const tagApi = {
  list: () => api.get<Tag[]>('/tags')
}

export const keywordApi = {
  list: (limit?: number) => api.get<Keyword[]>('/keywords', { params: { limit } })
}

export const statsApi = {
  get: () => api.get<Stats>('/stats')
}

export const healthApi = {
  check: () => api.get('/health')
}

export const customRuleApi = {
  listRules: (category?: string, enabledOnly: boolean = true) =>
    api.get<CustomCategoryRule[]>('/category-rules', { params: { category, enabled_only: enabledOnly } }),

  createRule: (data: { category: string; keyword: string; weight: number }) =>
    api.post<CustomCategoryRule>('/category-rules', data),

  toggleRule: (id: number) => api.put(`/category-rules/${id}/toggle`),

  deleteRule: (id: number) => api.delete(`/category-rules/${id}`)
}

export const customTagApi = {
  listWords: (category?: string, enabledOnly: boolean = true) =>
    api.get<CustomTagWord[]>('/tag-words', { params: { category, enabled_only: enabledOnly } }),

  createWord: (data: { word: string; category?: string; weight: number }) =>
    api.post<CustomTagWord>('/tag-words', data),

  toggleWord: (id: number) => api.put(`/tag-words/${id}/toggle`),

  deleteWord: (id: number) => api.delete(`/tag-words/${id}`)
}

export default api
