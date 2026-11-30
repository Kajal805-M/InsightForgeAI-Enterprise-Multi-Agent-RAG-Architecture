import os
import hashlib
import logging
from fastapi import UploadFile
from sqlalchemy.orm import Session
from app.db.models import Document
from app.db.database import SessionLocal
from app.core.exceptions import AppException
from app.core.config import settings
from app.services import rag_service
from typing import List

logger = logging.getLogger(__name__)

UPLOAD_DIR = settings.UPLOAD_DIR
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt", ".csv", ".xlsx"}


def failure_reason(error: Exception) -> str:
    message = str(error)
    if "RESOURCE_EXHAUSTED" in message or "429" in message:
        return "Gemini's embedding quota is temporarily exhausted. Retry in a few minutes."
    if "API_KEY_INVALID" in message or "API key not valid" in message:
        return "The Gemini API key is invalid. Update the backend configuration and retry."
    if isinstance(error, AppException) and "Failed to load document" in error.message:
        return "The file could not be read. Check its format and encoding, then retry."
    if isinstance(error, FileNotFoundError):
        return "The uploaded file is missing from storage."
    return "Processing failed. Check backend logs and retry."

# Ensure upload directory exists
os.makedirs(UPLOAD_DIR, exist_ok=True)

def _get_file_extension(filename: str) -> str:
    _, ext = os.path.splitext(filename)
    return ext.lower()

async def save_document(db: Session, file: UploadFile) -> Document:
    ext = _get_file_extension(file.filename)
    if ext not in ALLOWED_EXTENSIONS:
        raise AppException(message=f"Unsupported file type. Allowed types: {', '.join(ALLOWED_EXTENSIONS)}")

    # Read content to compute hash for duplicate detection
    content = await file.read()
    file_hash = hashlib.sha256(content).hexdigest()
    
    # Check for duplicate
    existing_doc = db.query(Document).filter(Document.file_hash == file_hash).first()
    if existing_doc:
        raise AppException(message="This document has already been uploaded.", status_code=409)

    file_size = len(content)
    file_path = os.path.join(UPLOAD_DIR, f"{file_hash}{ext}")

    # Save to disk
    with open(file_path, "wb") as buffer:
        buffer.write(content)

    # Save to database
    db_doc = Document(
        filename=file.filename,
        file_type=ext[1:].upper(), # Remove dot, e.g., PDF
        file_size_bytes=file_size,
        file_hash=file_hash,
        file_path=file_path
    )
    db.add(db_doc)
    db.commit()
    db.refresh(db_doc)

    return db_doc

def get_all_documents(db: Session) -> List[Document]:
    return db.query(Document).order_by(Document.created_at.desc()).all()

def process_document_background(document_id: int, file_path: str, file_type: str, filename: str) -> None:
    """
    Background task to run RAG ingestion and update document status.
    """
    db = SessionLocal()
    try:
        doc = db.query(Document).filter(Document.id == document_id).first()
        if doc:
            doc.status = "Processing"
            doc.error_message = None
            db.commit()

        # Run RAG pipeline
        rag_service.ingest_document(file_path, file_type, document_id, filename)

        if doc:
            doc.status = "Ready"
            doc.error_message = None
            db.commit()
    except Exception as e:
        logger.exception("Document %s (%s) indexing failed", document_id, filename)
        if doc:
            doc.status = "Failed"
            doc.error_message = failure_reason(e)
            db.commit()
    finally:
        db.close()


def reindex_existing_documents() -> None:
    """Restore searchable vectors for saved documents after an embedding model change."""
    db = SessionLocal()
    try:
        store = rag_service.get_vector_store()
        documents = db.query(Document).filter(Document.status.in_(["Ready", "Failed", "Processing"])).all()
        for doc in documents:
            existing = store.get(where={"document_id": doc.id}, include=[])["ids"]
            if existing and doc.status == "Ready":
                continue
            if existing:
                store.delete(ids=existing)
            if not os.path.isfile(doc.file_path):
                logger.error("Cannot reindex document %s: uploaded file is missing", doc.id)
                doc.status = "Failed"
                doc.error_message = "The uploaded file is missing from storage."
                db.commit()
                continue
            doc.status = "Processing"
            doc.error_message = None
            db.commit()
            try:
                rag_service.ingest_document(doc.file_path, doc.file_type, doc.id, doc.filename)
            except Exception as exc:
                logger.exception("Could not reindex document %s", doc.id)
                doc.status = "Failed"
                doc.error_message = failure_reason(exc)
            else:
                doc.status = "Ready"
                doc.error_message = None
                logger.info("Reindexed document %s", doc.id)
            db.commit()
    except Exception:
        logger.exception("Document reindexing could not start")
    finally:
        db.close()
