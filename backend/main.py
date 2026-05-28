import os
import uuid
import shutil
from datetime import datetime
from typing import List, Optional
from pathlib import Path
from fastapi import FastAPI, File, UploadFile, Depends, HTTPException, Query, Body
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_

from database import engine, get_db, Base
from models import Document, Keyword, Tag, Category, CustomCategoryRule, CustomTagWord, DocumentLink, DocumentAttachment
from schemas import (
    DocumentResponse,
    DocumentListResponse,
    SearchQuery,
    BatchUploadResponse,
    TagResponse,
    KeywordResponse,
    CustomCategoryRuleCreate,
    CustomCategoryRuleResponse,
    CustomTagWordCreate,
    CustomTagWordResponse,
    DocumentRelationsResponse,
    DocumentLinkResponse,
    DocumentAttachmentResponse,
    SummaryRequest,
    SummaryResponse
)
from file_parser import FileParser
from llm_processor import LLMProcessor
from content_analyzer import ContentAnalyzer
from config import UPLOAD_DIR, ALLOWED_EXTENSIONS, MAX_FILE_SIZE, CATEGORIES

Base.metadata.create_all(bind=engine)

app = FastAPI(title="文档智能处理系统", description="支持批量上传、智能分类、关键词提取、全文检索的文档管理系统")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

llm_processor = LLMProcessor()
file_parser = FileParser()
content_analyzer = ContentAnalyzer()


def init_categories(db: Session):
    for cat_name in CATEGORIES:
        existing = db.query(Category).filter(Category.name == cat_name).first()
        if not existing:
            db.add(Category(name=cat_name))
    db.commit()


@app.on_event("startup")
async def startup_event():
    db = next(get_db())
    init_categories(db)
    llm_processor.reload_custom_rules(db)
    db.close()


@app.get("/api/health")
async def health_check():
    return {"status": "ok", "message": "文档智能处理系统运行正常"}


def process_document_links_attachments(db: Session, document_id: int, content: str):
    db.query(DocumentLink).filter(DocumentLink.document_id == document_id).delete()
    db.query(DocumentAttachment).filter(DocumentAttachment.document_id == document_id).delete()

    links = content_analyzer.extract_links(content)
    for link_data in links:
        link = DocumentLink(
            document_id=document_id,
            link_type=link_data['link_type'],
            link_url=link_data['link_url'],
            link_text=link_data.get('link_text'),
            position=link_data.get('position')
        )
        db.add(link)

    attachments = content_analyzer.extract_attachments(content)
    for att_data in attachments:
        attachment = DocumentAttachment(
            document_id=document_id,
            filename=att_data['filename'],
            file_type=att_data.get('file_type'),
            description=att_data.get('description')
        )
        db.add(attachment)

    db.commit()


@app.post("/api/documents/upload", response_model=DocumentResponse)
async def upload_document(file: UploadFile = File(...), db: Session = Depends(get_db)):
    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"不支持的文件类型: {ext}")

    file_content = await file.read()
    if len(file_content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="文件过大，最大支持50MB")

    file_id = str(uuid.uuid4())
    save_filename = f"{file_id}{ext}"
    save_path = UPLOAD_DIR / save_filename

    with open(save_path, "wb") as f:
        f.write(file_content)

    try:
        title, content = file_parser.parse(str(save_path))
    except Exception as e:
        os.remove(save_path)
        raise HTTPException(status_code=500, detail=f"文件解析失败: {str(e)}")

    file_type = file_parser.get_file_type(str(save_path))

    document = Document(
        title=title,
        filename=file.filename,
        file_path=str(save_path),
        file_type=file_type,
        file_size=len(file_content),
        content=content,
        archived=False
    )
    db.add(document)
    db.commit()
    db.refresh(document)

    try:
        llm_processor.reload_custom_rules(db)
        process_result = await llm_processor.process_document(title, content)

        document.category = process_result["category"]
        document.summary = process_result["summary"]
        document.process_time = datetime.utcnow()

        for kw in process_result["keywords"]:
            keyword = db.query(Keyword).filter(Keyword.keyword == kw).first()
            if not keyword:
                keyword = Keyword(keyword=kw, frequency=1)
            else:
                keyword.frequency += 1
            document.keywords.append(keyword)

        for tag_name in process_result["tags"]:
            tag = db.query(Tag).filter(Tag.name == tag_name).first()
            if not tag:
                tag = Tag(name=tag_name)
            document.tags.append(tag)

        category = db.query(Category).filter(Category.name == process_result["category"]).first()
        if category:
            category.document_count += 1

        process_document_links_attachments(db, document.id, content)

        db.commit()
        db.refresh(document)
    except Exception as e:
        print(f"智能处理失败: {e}")

    return DocumentResponse(
        id=document.id,
        title=document.title,
        filename=document.filename,
        file_type=document.file_type,
        file_size=document.file_size,
        category=document.category,
        summary=document.summary,
        archived=document.archived,
        upload_time=document.upload_time,
        process_time=document.process_time,
        keywords=[kw.keyword for kw in document.keywords],
        tags=[tag.name for tag in document.tags]
    )


@app.post("/api/documents/upload/batch", response_model=BatchUploadResponse)
async def upload_documents_batch(files: List[UploadFile] = File(...), db: Session = Depends(get_db)):
    success_count = 0
    failed_count = 0
    documents = []

    for file in files:
        try:
            ext = Path(file.filename).suffix.lower()
            if ext not in ALLOWED_EXTENSIONS:
                failed_count += 1
                continue

            file_content = await file.read()
            if len(file_content) > MAX_FILE_SIZE:
                failed_count += 1
                continue

            file_id = str(uuid.uuid4())
            save_filename = f"{file_id}{ext}"
            save_path = UPLOAD_DIR / save_filename

            with open(save_path, "wb") as f:
                f.write(file_content)

            try:
                title, content = file_parser.parse(str(save_path))
            except Exception:
                os.remove(save_path)
                failed_count += 1
                continue

            file_type = file_parser.get_file_type(str(save_path))

            document = Document(
                title=title,
                filename=file.filename,
                file_path=str(save_path),
                file_type=file_type,
                file_size=len(file_content),
                content=content,
                archived=False
            )
            db.add(document)
            db.commit()
            db.refresh(document)

            try:
                llm_processor.reload_custom_rules(db)
                process_result = await llm_processor.process_document(title, content)

                document.category = process_result["category"]
                document.summary = process_result["summary"]
                document.process_time = datetime.utcnow()

                for kw in process_result["keywords"]:
                    keyword = db.query(Keyword).filter(Keyword.keyword == kw).first()
                    if not keyword:
                        keyword = Keyword(keyword=kw, frequency=1)
                    else:
                        keyword.frequency += 1
                    document.keywords.append(keyword)

                for tag_name in process_result["tags"]:
                    tag = db.query(Tag).filter(Tag.name == tag_name).first()
                    if not tag:
                        tag = Tag(name=tag_name)
                    document.tags.append(tag)

                category = db.query(Category).filter(Category.name == process_result["category"]).first()
                if category:
                    category.document_count += 1

                process_document_links_attachments(db, document.id, content)

                db.commit()
                db.refresh(document)
            except Exception as e:
                print(f"智能处理失败: {e}")

            documents.append(DocumentResponse(
                id=document.id,
                title=document.title,
                filename=document.filename,
                file_type=document.file_type,
                file_size=document.file_size,
                category=document.category,
                summary=document.summary,
                archived=document.archived,
                upload_time=document.upload_time,
                process_time=document.process_time,
                keywords=[kw.keyword for kw in document.keywords],
                tags=[tag.name for tag in document.tags]
            ))
            success_count += 1
        except Exception as e:
            print(f"上传失败: {e}")
            failed_count += 1

    return BatchUploadResponse(
        success=success_count,
        failed=failed_count,
        documents=documents
    )


@app.get("/api/documents", response_model=DocumentListResponse)
async def get_documents(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    category: Optional[str] = None,
    archived: Optional[bool] = False,
    tag: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(Document)

    if category:
        query = query.filter(Document.category == category)
    if archived is not None:
        query = query.filter(Document.archived == archived)
    if tag:
        query = query.join(Document.tags).filter(Tag.name == tag)

    total = query.count()
    documents = query.order_by(Document.upload_time.desc()).offset((page - 1) * page_size).limit(page_size).all()

    return DocumentListResponse(
        total=total,
        items=[
            DocumentResponse(
                id=doc.id,
                title=doc.title,
                filename=doc.filename,
                file_type=doc.file_type,
                file_size=doc.file_size,
                category=doc.category,
                summary=doc.summary,
                archived=doc.archived,
                upload_time=doc.upload_time,
                process_time=doc.process_time,
                keywords=[kw.keyword for kw in doc.keywords],
                tags=[tag.name for tag in doc.tags]
            )
            for doc in documents
        ]
    )


@app.get("/api/documents/{document_id}", response_model=DocumentResponse)
async def get_document(document_id: int, db: Session = Depends(get_db)):
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="文档不存在")

    return DocumentResponse(
        id=document.id,
        title=document.title,
        filename=document.filename,
        file_type=document.file_type,
        file_size=document.file_size,
        category=document.category,
        summary=document.summary,
        archived=document.archived,
        upload_time=document.upload_time,
        process_time=document.process_time,
        keywords=[kw.keyword for kw in document.keywords],
        tags=[tag.name for tag in document.tags]
    )


@app.get("/api/documents/{document_id}/content")
async def get_document_content(document_id: int, db: Session = Depends(get_db)):
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="文档不存在")
    return {"content": document.content or ""}


@app.get("/api/documents/{document_id}/download")
async def download_document(document_id: int, db: Session = Depends(get_db)):
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="文档不存在")

    file_path = Path(document.file_path)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="文件已丢失")

    return FileResponse(
        path=str(file_path),
        filename=document.filename,
        media_type="application/octet-stream"
    )


@app.get("/api/documents/{document_id}/relations", response_model=DocumentRelationsResponse)
async def get_document_relations(document_id: int, db: Session = Depends(get_db)):
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="文档不存在")

    links = db.query(DocumentLink).filter(DocumentLink.document_id == document_id).all()
    attachments = db.query(DocumentAttachment).filter(DocumentAttachment.document_id == document_id).all()

    return DocumentRelationsResponse(
        document_id=document_id,
        links=[
            DocumentLinkResponse(
                id=link.id,
                link_type=link.link_type,
                link_url=link.link_url,
                link_text=link.link_text,
                position=link.position,
                created_at=link.created_at
            )
            for link in links
        ],
        attachments=[
            DocumentAttachmentResponse(
                id=att.id,
                filename=att.filename,
                file_type=att.file_type,
                description=att.description,
                created_at=att.created_at
            )
            for att in attachments
        ]
    )


@app.put("/api/documents/{document_id}/archive")
async def archive_document(document_id: int, db: Session = Depends(get_db)):
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="文档不存在")

    document.archived = True
    db.commit()
    return {"status": "success", "message": "文档已归档"}


@app.put("/api/documents/{document_id}/unarchive")
async def unarchive_document(document_id: int, db: Session = Depends(get_db)):
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="文档不存在")

    document.archived = False
    db.commit()
    return {"status": "success", "message": "文档已取消归档"}


@app.put("/api/documents/{document_id}")
async def update_document(
    document_id: int,
    title: Optional[str] = None,
    category: Optional[str] = None,
    tags: Optional[List[str]] = None,
    db: Session = Depends(get_db)
):
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="文档不存在")

    if title:
        document.title = title
    if category:
        old_category = document.category
        document.category = category

        old_cat = db.query(Category).filter(Category.name == old_category).first()
        if old_cat and old_cat.document_count > 0:
            old_cat.document_count -= 1

        new_cat = db.query(Category).filter(Category.name == category).first()
        if new_cat:
            new_cat.document_count += 1

    if tags is not None:
        document.tags.clear()
        for tag_name in tags:
            tag = db.query(Tag).filter(Tag.name == tag_name).first()
            if not tag:
                tag = Tag(name=tag_name)
            document.tags.append(tag)

    db.commit()
    return {"status": "success", "message": "文档已更新"}


@app.delete("/api/documents/{document_id}")
async def delete_document(document_id: int, db: Session = Depends(get_db)):
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="文档不存在")

    file_path = Path(document.file_path)
    if file_path.exists():
        os.remove(file_path)

    category = db.query(Category).filter(Category.name == document.category).first()
    if category and category.document_count > 0:
        category.document_count -= 1

    for kw in document.keywords:
        if kw.frequency > 1:
            kw.frequency -= 1
        else:
            db.delete(kw)

    db.query(DocumentLink).filter(DocumentLink.document_id == document_id).delete()
    db.query(DocumentAttachment).filter(DocumentAttachment.document_id == document_id).delete()

    db.delete(document)
    db.commit()
    return {"status": "success", "message": "文档已删除"}


@app.post("/api/documents/search", response_model=DocumentListResponse)
async def search_documents(
    search_query: SearchQuery,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    query = db.query(Document)

    if search_query.query:
        keyword = f"%{search_query.query}%"
        query = query.filter(
            or_(
                Document.title.like(keyword),
                Document.content.like(keyword),
                Document.summary.like(keyword)
            )
        )

    if search_query.category:
        query = query.filter(Document.category == search_query.category)

    if search_query.archived is not None:
        query = query.filter(Document.archived == search_query.archived)

    total = query.count()
    documents = query.order_by(Document.upload_time.desc()).offset((page - 1) * page_size).limit(page_size).all()

    return DocumentListResponse(
        total=total,
        items=[
            DocumentResponse(
                id=doc.id,
                title=doc.title,
                filename=doc.filename,
                file_type=doc.file_type,
                file_size=doc.file_size,
                category=doc.category,
                summary=doc.summary,
                archived=doc.archived,
                upload_time=doc.upload_time,
                process_time=doc.process_time,
                keywords=[kw.keyword for kw in doc.keywords],
                tags=[tag.name for tag in doc.tags]
            )
            for doc in documents
        ]
    )


@app.post("/api/summary/generate", response_model=SummaryResponse)
async def generate_summary(
    request: SummaryRequest,
    title: Optional[str] = Query("", description="文档标题")
):
    summary = content_analyzer.generate_summary(
        title=title,
        content=request.content,
        max_length=request.max_length,
        style=request.style
    )
    return SummaryResponse(summary=summary)


@app.post("/api/summary/structured")
async def generate_structured_summary(
    content: str = Body(..., embed=True),
    title: str = Body("", embed=True)
):
    result = content_analyzer.generate_structured_summary(title, content)
    return result


@app.get("/api/categories")
async def get_categories(db: Session = Depends(get_db)):
    categories = db.query(Category).all()
    return [{"name": cat.name, "count": cat.document_count} for cat in categories]


@app.get("/api/tags", response_model=List[TagResponse])
async def get_tags(db: Session = Depends(get_db)):
    tags = db.query(Tag).all()
    return [TagResponse(id=tag.id, name=tag.name, color=tag.color) for tag in tags]


@app.get("/api/keywords", response_model=List[KeywordResponse])
async def get_keywords(limit: int = Query(50, ge=1, le=200), db: Session = Depends(get_db)):
    keywords = db.query(Keyword).order_by(Keyword.frequency.desc()).limit(limit).all()
    return [KeywordResponse(id=kw.id, keyword=kw.keyword, frequency=kw.frequency) for kw in keywords]


@app.get("/api/category-rules", response_model=List[CustomCategoryRuleResponse])
async def get_category_rules(
    category: Optional[str] = None,
    enabled_only: bool = True,
    db: Session = Depends(get_db)
):
    query = db.query(CustomCategoryRule)
    if category:
        query = query.filter(CustomCategoryRule.category == category)
    if enabled_only:
        query = query.filter(CustomCategoryRule.is_enabled == True)
    rules = query.order_by(CustomCategoryRule.category, CustomCategoryRule.weight.desc()).all()
    return rules


@app.post("/api/category-rules", response_model=CustomCategoryRuleResponse)
async def create_category_rule(
    rule: CustomCategoryRuleCreate,
    db: Session = Depends(get_db)
):
    existing = db.query(CustomCategoryRule).filter(
        CustomCategoryRule.category == rule.category,
        CustomCategoryRule.keyword == rule.keyword
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="该分类规则已存在")

    new_rule = CustomCategoryRule(
        category=rule.category,
        keyword=rule.keyword,
        weight=rule.weight
    )
    db.add(new_rule)
    db.commit()
    db.refresh(new_rule)

    llm_processor.reload_custom_rules(db)

    return new_rule


@app.put("/api/category-rules/{rule_id}/toggle")
async def toggle_category_rule(rule_id: int, db: Session = Depends(get_db)):
    rule = db.query(CustomCategoryRule).filter(CustomCategoryRule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=404, detail="规则不存在")

    rule.is_enabled = not rule.is_enabled
    db.commit()

    llm_processor.reload_custom_rules(db)

    return {"status": "success", "is_enabled": rule.is_enabled}


@app.delete("/api/category-rules/{rule_id}")
async def delete_category_rule(rule_id: int, db: Session = Depends(get_db)):
    rule = db.query(CustomCategoryRule).filter(CustomCategoryRule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=404, detail="规则不存在")

    db.delete(rule)
    db.commit()

    llm_processor.reload_custom_rules(db)

    return {"status": "success", "message": "规则已删除"}


@app.get("/api/tag-words", response_model=List[CustomTagWordResponse])
async def get_tag_words(
    category: Optional[str] = None,
    enabled_only: bool = True,
    db: Session = Depends(get_db)
):
    query = db.query(CustomTagWord)
    if category:
        query = query.filter(CustomTagWord.category == category)
    if enabled_only:
        query = query.filter(CustomTagWord.is_enabled == True)
    words = query.order_by(CustomTagWord.weight.desc()).all()
    return words


@app.post("/api/tag-words", response_model=CustomTagWordResponse)
async def create_tag_word(
    tag_word: CustomTagWordCreate,
    db: Session = Depends(get_db)
):
    existing = db.query(CustomTagWord).filter(CustomTagWord.word == tag_word.word).first()
    if existing:
        raise HTTPException(status_code=400, detail="该标签词已存在")

    new_word = CustomTagWord(
        word=tag_word.word,
        category=tag_word.category,
        weight=tag_word.weight
    )
    db.add(new_word)
    db.commit()
    db.refresh(new_word)

    llm_processor.reload_custom_rules(db)

    return new_word


@app.put("/api/tag-words/{word_id}/toggle")
async def toggle_tag_word(word_id: int, db: Session = Depends(get_db)):
    word = db.query(CustomTagWord).filter(CustomTagWord.id == word_id).first()
    if not word:
        raise HTTPException(status_code=404, detail="标签词不存在")

    word.is_enabled = not word.is_enabled
    db.commit()

    llm_processor.reload_custom_rules(db)

    return {"status": "success", "is_enabled": word.is_enabled}


@app.delete("/api/tag-words/{word_id}")
async def delete_tag_word(word_id: int, db: Session = Depends(get_db)):
    word = db.query(CustomTagWord).filter(CustomTagWord.id == word_id).first()
    if not word:
        raise HTTPException(status_code=404, detail="标签词不存在")

    db.delete(word)
    db.commit()

    llm_processor.reload_custom_rules(db)

    return {"status": "success", "message": "标签词已删除"}


@app.get("/api/stats")
async def get_stats(db: Session = Depends(get_db)):
    total_docs = db.query(Document).count()
    archived_docs = db.query(Document).filter(Document.archived == True).count()
    total_categories = db.query(Category).count()
    total_tags = db.query(Tag).count()
    total_links = db.query(DocumentLink).count()
    total_attachments = db.query(DocumentAttachment).count()
    total_custom_rules = db.query(CustomCategoryRule).filter(CustomCategoryRule.is_enabled == True).count()
    total_custom_tags = db.query(CustomTagWord).filter(CustomTagWord.is_enabled == True).count()

    category_stats = db.query(Category.name, Category.document_count).all()

    return {
        "total_documents": total_docs,
        "archived_documents": archived_docs,
        "active_documents": total_docs - archived_docs,
        "total_categories": total_categories,
        "total_tags": total_tags,
        "total_links": total_links,
        "total_attachments": total_attachments,
        "total_custom_rules": total_custom_rules,
        "total_custom_tags": total_custom_tags,
        "category_distribution": [{"name": name, "count": count} for name, count in category_stats]
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
