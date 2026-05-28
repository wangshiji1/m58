export interface Document {
  id: number
  title: string
  filename: string
  file_type: string
  file_size: number
  category: string | null
  summary: string | null
  archived: boolean
  upload_time: string
  process_time: string | null
  keywords: string[]
  tags: string[]
}

export interface DocumentListResponse {
  total: number
  items: Document[]
}

export interface Category {
  name: string
  count: number
}

export interface Tag {
  id: number
  name: string
  color: string
}

export interface Keyword {
  id: number
  keyword: string
  frequency: number
}

export interface Stats {
  total_documents: number
  archived_documents: number
  active_documents: number
  total_categories: number
  total_tags: number
  category_distribution: { name: string; count: number }[]
}

export interface SearchQuery {
  query: string
  category?: string
  archived?: boolean
}

export interface BatchUploadResponse {
  success: number
  failed: number
  documents: Document[]
}

export interface CustomCategoryRule {
  id: number
  category: string
  keyword: string
  weight: number
  is_enabled: boolean
  created_at: string
}

export interface CustomTagWord {
  id: number
  word: string
  category: string | null
  weight: number
  is_enabled: boolean
  created_at: string
}

export interface DocumentLink {
  id: number
  link_type: string
  url: string
  text: string | null
  location: number | null
  created_at: string
}

export interface DocumentAttachment {
  id: number
  filename: string
  file_type: string | null
  description: string | null
  location: number | null
  created_at: string
}

export interface DocumentRelations {
  document_id: number
  links: DocumentLink[]
  attachments: DocumentAttachment[]
}

export interface StructuredSummary {
  short: string
  medium: string
  long: string
  keywords: string[]
  topics: string[]
  sentence_count: number
  word_count: number
}
