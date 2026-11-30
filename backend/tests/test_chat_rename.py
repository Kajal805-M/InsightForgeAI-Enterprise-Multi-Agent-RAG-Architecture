from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.api.v1.endpoints.chat import RenameSessionRequest, rename_session
from app.db.database import Base
from app.db.models import ChatMessage, ChatSession


def test_rename_chat_persists_without_changing_messages():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        chat = ChatSession(title="New Chat Session")
        db.add(chat)
        db.flush()
        db.add(ChatMessage(session_id=chat.id, sender="User", content="hello"))
        db.commit()
        chat_id = chat.id

        renamed = rename_session(chat_id, RenameSessionRequest(title="  Project notes  "), db)
        assert renamed["title"] == "Project notes"

    with Session(engine) as db:
        assert db.get(ChatSession, chat_id).title == "Project notes"
        assert db.query(ChatMessage).filter_by(session_id=chat_id).one().content == "hello"


def test_rename_chat_rejects_blank_and_missing_sessions():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        for title, expected_status in [("   ", 422), ("x" * 101, 422), ("Valid", 404)]:
            try:
                rename_session(999, RenameSessionRequest(title=title), db)
            except HTTPException as error:
                assert error.status_code == expected_status
            else:
                raise AssertionError(f"Renaming accepted invalid input: {title!r}")
