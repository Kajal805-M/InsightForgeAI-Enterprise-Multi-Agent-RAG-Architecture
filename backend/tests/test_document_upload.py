import asyncio
from io import BytesIO
from unittest.mock import patch

from fastapi import UploadFile
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.core.exceptions import AppException
from app.db.database import Base
from app.services import document_service


def test_upload_saves_file_and_rejects_duplicate(tmp_path):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)

    with Session(engine) as db, patch.object(document_service, "UPLOAD_DIR", str(tmp_path)):
        first = UploadFile(file=BytesIO(b"Quarterly results"), filename="results.txt")
        saved = asyncio.run(document_service.save_document(db, first))
        assert saved.status == "Uploaded"
        assert (tmp_path / f"{saved.file_hash}.txt").read_bytes() == b"Quarterly results"

        duplicate = UploadFile(file=BytesIO(b"Quarterly results"), filename="copy.txt")
        try:
            asyncio.run(document_service.save_document(db, duplicate))
        except AppException as exc:
            assert exc.status_code == 409
        else:
            raise AssertionError("Duplicate upload was accepted")
