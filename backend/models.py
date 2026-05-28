from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, ForeignKey, Table, Float
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base

document_keywords = Table(
    'document_keywords',
    Base.metadata,
    Column('document_id', Integer, ForeignKey('documents.id'), primary_key=True),
    Column('keyword_id', Integer, ForeignKey('keywords.id'), primary_key=True)
)

document_tags = Table(
    'document_tags',
    Base.metadata,
    Column('document_id', Integer, ForeignKey('documents.id'), primary_key=True),
    Column('tag_id', Integer, ForeignKey('tags.id'), primary_key=True)
)


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(500), nullable=False)
    filename = Column(String(500), nullable=False)
    file_path = Column(String(1000), nullable=False)
    file_type = Column(String(50), nullable=False)
    file_size = Column(Integer, nullable=False)
    content = Column(Text, nullable=True)
    category = Column(String(100), nullable=True)
    summary = Column(Text, nullable=True)
    archived = Column(Boolean, default=False)
    upload_time = Column(DateTime, default=datetime.utcnow)
    process_time = Column(DateTime, nullable=True)

    keywords = relationship(
        "Keyword",
        secondary=document_keywords,
        back_populates="documents"
    )
    tags = relationship(
        "Tag",
        secondary=document_tags,
        back_populates="documents"
    )


class Keyword(Base):
    __tablename__ = "keywords"

    id = Column(Integer, primary_key=True, index=True)
    keyword = Column(String(200), unique=True, nullable=False, index=True)
    frequency = Column(Integer, default=1)

    documents = relationship(
        "Document",
        secondary=document_keywords,
        back_populates="keywords"
    )


class Tag(Base):
    __tablename__ = "tags"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False, index=True)
    color = Column(String(50), default="#3b82f6")

    documents = relationship(
        "Document",
        secondary=document_tags,
        back_populates="tags"
    )


class Category(Base):
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False, index=True)
    description = Column(String(500), nullable=True)
    document_count = Column(Integer, default=0)


class CustomCategoryRule(Base):
    __tablename__ = "custom_category_rules"

    id = Column(Integer, primary_key=True, index=True)
    category = Column(String(100), nullable=False, index=True)
    keyword = Column(String(200), nullable=False, index=True)
    weight = Column(Float, default=2.0)
    is_enabled = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class CustomTagWord(Base):
    __tablename__ = "custom_tag_words"

    id = Column(Integer, primary_key=True, index=True)
    word = Column(String(100), unique=True, nullable=False, index=True)
    category = Column(String(100), nullable=True)
    weight = Column(Float, default=1.0)
    is_enabled = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class DocumentLink(Base):
    __tablename__ = "document_links"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey('documents.id'), nullable=False, index=True)
    link_type = Column(String(50), nullable=False)
    link_url = Column(String(1000), nullable=False)
    link_text = Column(String(500), nullable=True)
    position = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class DocumentAttachment(Base):
    __tablename__ = "document_attachments"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey('documents.id'), nullable=False, index=True)
    filename = Column(String(500), nullable=False)
    file_type = Column(String(100), nullable=True)
    file_path = Column(String(1000), nullable=True)
    description = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
