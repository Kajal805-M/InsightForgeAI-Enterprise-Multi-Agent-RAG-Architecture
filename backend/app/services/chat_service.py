import json
import asyncio
from typing import AsyncGenerator
from sqlalchemy.orm import Session
from langchain_core.messages import HumanMessage
from app.core.config import settings
from app.core.llm import get_llm
from app.db.models import ChatSession, ChatMessage
import logging
from app.agents.graph import create_multi_agent_graph

logger = logging.getLogger(__name__)

# Instantiate the graph orchestrator
app_graph = create_multi_agent_graph()

async def stream_chat(session_id: int, query: str, db: Session) -> AsyncGenerator[str, None]:
    """
    Orchestrates the LangGraph Multi-Agent RAG process and streams events via SSE.
    """
    # Save User Message
    user_msg = ChatMessage(session_id=session_id, sender="User", content=query)
    db.add(user_msg)
    db.commit()

    initial_state = {
        "messages": [HumanMessage(content=query)]
    }

    full_response = ""
    citations = set()

    try:
        if not settings.GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY is not configured")
        yield f"data: {json.dumps({'type': 'status', 'content': 'Searching uploaded documents...'})}\n\n"
        async with asyncio.timeout(45):
            async for update in app_graph.astream(initial_state, stream_mode="updates"):
                if "Retriever" in update:
                    for doc in (update["Retriever"] or {}).get("context", []):
                        filename = (doc.get("metadata") or {}).get("filename")
                        if filename:
                            citations.add(filename)
                    yield f"data: {json.dumps({'type': 'status', 'content': 'Writing the answer...'})}\n\n"
                if "Report" in update:
                    report = (update["Report"] or {}).get("report", "")
                    if report:
                        full_response = report
                        yield f"data: {json.dumps({'type': 'token', 'content': report})}\n\n"

        # Emit citations to the frontend
        if citations:
            yield f"data: {json.dumps({'type': 'citations', 'content': list(citations)})}\n\n"

        if not full_response.strip():
            yield f"data: {json.dumps({'type': 'error', 'content': 'No answer was generated. Please try again.'})}\n\n"

    except TimeoutError:
        logger.warning("Chat request timed out for session %s", session_id)
        yield f"data: {json.dumps({'type': 'error', 'content': 'The answer timed out after 45 seconds. Please try again.'})}\n\n"
    except Exception as e:
        logger.exception("Chat workflow failed for session %s", session_id)
        error_msg = str(e)
        if "429" in error_msg or "RESOURCE_EXHAUSTED" in error_msg or "Quota exceeded" in error_msg:
            friendly_msg = "Gemini API quota or rate limit reached. Check your Google AI Studio limits and try again later."
        elif "GEMINI_API_KEY is not configured" in error_msg:
            friendly_msg = "GEMINI_API_KEY is missing from the backend configuration."
        elif "API_KEY_INVALID" in error_msg or "401" in error_msg or "403" in error_msg:
            friendly_msg = "Gemini rejected the API key or access to this model. Check the backend API key and model access."
        elif "404" in error_msg or "NOT_FOUND" in error_msg:
            friendly_msg = "A configured Gemini model is unavailable. Check the backend model settings and logs."
        else:
            friendly_msg = "The AI request failed. Check the backend logs for details."
        yield f"data: {json.dumps({'type': 'error', 'content': friendly_msg})}\n\n"
    finally:
        if full_response.strip():
            ai_msg = ChatMessage(session_id=session_id, sender="AI", content=full_response)
            db.add(ai_msg)
            db.commit()
    yield f"data: {json.dumps({'type': 'end'})}\n\n"
