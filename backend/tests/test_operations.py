import sqlite3
from unittest.mock import patch
import zipfile

from fastapi import BackgroundTasks
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.api.v1.endpoints.documents import retry_document
from app.core.exceptions import AppException
from app.db.database import Base, ensure_schema
from app.db.models import Document
from app.services import document_service
from app.services.document_service import failure_reason
from scripts.backup_data import create_backup


def test_failed_document_can_be_retried(tmp_path):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    source = tmp_path / "sales.csv"
    source.write_text("id,amount\n1,10\n", encoding="utf-8")
    with Session(engine) as db:
        document = Document(filename="sales.csv", file_type="CSV", file_size_bytes=15,
                            file_hash="test-hash", file_path=str(source), status="Failed",
                            error_message="Quota exceeded")
        db.add(document)
        db.commit()
        tasks = BackgroundTasks()
        result = retry_document(document.id, tasks, db)
        assert result.status == "Uploaded"
        assert result.error_message is None
        assert len(tasks.tasks) == 1
        try:
            retry_document(document.id, BackgroundTasks(), db)
        except AppException as exc:
            assert exc.status_code == 409
        else:
            raise AssertionError("A second retry was accepted")


def test_quota_failure_has_readable_reason():
    reason = failure_reason(RuntimeError("429 RESOURCE_EXHAUSTED"))
    assert "quota" in reason.lower()
    assert "429" not in reason


def test_background_failure_is_recorded(tmp_path):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    source = tmp_path / "sales.csv"
    source.write_text("id\n1\n", encoding="utf-8")
    with Session(engine) as db:
        document = Document(filename="sales.csv", file_type="CSV", file_size_bytes=5,
                            file_hash="failure-hash", file_path=str(source))
        db.add(document)
        db.commit()
        document_id = document.id
    with patch.object(document_service, "SessionLocal", side_effect=lambda: Session(engine)), \
         patch.object(document_service.rag_service, "ingest_document", side_effect=RuntimeError("429 RESOURCE_EXHAUSTED")), \
         patch.object(document_service.logger, "exception"):
        document_service.process_document_background(document_id, str(source), "CSV", "sales.csv")
    with Session(engine) as db:
        saved = db.get(Document, document_id)
        assert saved.status == "Failed"
        assert "quota" in saved.error_message.lower()


def test_existing_sqlite_schema_gets_error_column(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'old.db'}")
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE documents (id INTEGER PRIMARY KEY, filename VARCHAR)"))
    with patch("app.db.database.engine", engine):
        ensure_schema()
    assert "error_message" in {column["name"] for column in inspect(engine).get_columns("documents")}


def test_backup_contains_database_and_uploads(tmp_path):
    database = tmp_path / "source.db"
    with sqlite3.connect(database) as connection:
        connection.execute("CREATE TABLE sample (value TEXT)")
        connection.execute("INSERT INTO sample VALUES ('saved')")
    uploads = tmp_path / "uploads"
    uploads.mkdir()
    (uploads / "sales.csv").write_text("id\n1\n", encoding="utf-8")

    archive = create_backup(tmp_path / "backups", f"sqlite:///{database.as_posix()}", uploads)

    with zipfile.ZipFile(archive) as bundle:
        assert set(bundle.namelist()) == {"enterprise_rag.db", "uploads/sales.csv", "manifest.json"}
        assert bundle.read("uploads/sales.csv") == (uploads / "sales.csv").read_bytes()
        restored = tmp_path / "restored.db"
        restored.write_bytes(bundle.read("enterprise_rag.db"))
    with sqlite3.connect(restored) as connection:
        assert connection.execute("SELECT value FROM sample").fetchone() == ("saved",)
