from pydantic import BaseModel
from datetime import datetime
from typing import List, Optional


class DocumentBase(BaseModel):
    title: str
    category: Optional[str] = None
    summary: Optional[str] = None
    archived: bool = False


class DocumentCreate(DocumentBase):
    pass


class DocumentResponse(DocumentBase):
    id: int
    filename: str
    file_type: str
    file_size: int
    upload_time: datetime
    process_time: Optional[datetime] = None
    keywords: List[str] = []
    tags: List[str] = []

    class Config:
        from_attributes = True


class DocumentListResponse(BaseModel):
    total: int
    items: List[DocumentResponse]


class KeywordResponse(BaseModel):
    id: int
    keyword: str
    frequency: int


class TagResponse(BaseModel):
    id: int
    name: str
    color: Optional[str] = None


class SearchQuery(BaseModel):
    query: str
    category: Optional[str] = None
    archived: Optional[bool] = False


class ProcessRequest(BaseModel):
    document_id: int


class BatchUploadResponse(BaseModel):
    success: int
    failed: int
    documents: List[DocumentResponse]


class CustomCategoryRuleCreate(BaseModel):
    category: str
    keyword: str
    weight: float = 2.0


class CustomCategoryRuleResponse(BaseModel):
    id: int
    category: str
    keyword: str
    weight: float
    is_enabled: bool
    created_at: datetime

    class Config:
        from_attributes = True


class CustomTagWordCreate(BaseModel):
    word: str
    category: str | None = None
    weight: float = 1.0


class CustomTagWordResponse(BaseModel):
    id: int
    word: str
    category: str | None
    weight: float
    is_enabled: bool
    created_at: datetime

    class Config:
        from_attributes = True


class DocumentLinkResponse(BaseModel):
    id: int
    link_type: str
    link_url: str
    link_text: str | None
    position: int | None
    created_at: datetime

    class Config:
        from_attributes = True


class DocumentAttachmentResponse(BaseModel):
    id: int
    filename: str
    file_type: str | None
    description: str | None
    created_at: datetime

    class Config:
        from_attributes = True


class DocumentRelationsResponse(BaseModel):
    document_id: int
    links: List[DocumentLinkResponse]
    attachments: List[DocumentAttachmentResponse]


class SummaryRequest(BaseModel):
    content: str
    max_length: int = 200
    style: str = "balanced"


class SummaryResponse(BaseModel):
    summary: str
