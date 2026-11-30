import logging
import asyncio
from typing import Dict, Any
from langchain_core.messages import HumanMessage
from app.core.llm import get_llm
from app.services import rag_service
from .state import AgentState

logger = logging.getLogger(__name__)

def extract_text(content: Any) -> str:
    if isinstance(content, list):
        # Extract text from a list of parts (e.g., [{'type': 'text', 'text': '...'}])
        return " ".join([part.get("text", "") if isinstance(part, dict) else str(part) for part in content])
    return str(content)

async def planner_node(state: AgentState) -> Dict[str, Any]:
    logger.info("--- PLANNER AGENT ---")
    user_query = state["messages"][-1].content
    return {"plan": f"Find relevant uploaded document passages and answer: {user_query}"}

async def retriever_node(state: AgentState) -> Dict[str, Any]:
    logger.info("--- RETRIEVER AGENT ---")
    user_query = state["messages"][-1].content
    if user_query.strip().lower().rstrip("!?. ") in {"hi", "hello", "hey", "hi there", "hello there"}:
        return {"context": []}
    # The embedding call is synchronous; run it off the event loop so SSE stays responsive.
    retrieved_docs = await asyncio.to_thread(rag_service.search_context, query=user_query, limit=5)
    return {"context": retrieved_docs}

async def analysis_node(state: AgentState) -> Dict[str, Any]:
    logger.info("--- ANALYSIS AGENT ---")
    user_query = state["messages"][-1].content
    if user_query.strip().lower().rstrip("!?. ") in {"hi", "hello", "hey", "hi there", "hello there"}:
        return {"analysis": "Hello! Upload a document and ask me a question about it. I can summarize it and cite the source."}
    context = state.get("context", [])
    if not context:
        return {"analysis": "I couldn't find relevant text in the uploaded documents. Check that a document shows Ready, then ask a more specific question."}

    llm = get_llm()
    context_str = "\n\n".join(
        f"Source: {(item.get('metadata') or {}).get('filename', 'Unknown')}\nContent: {item.get('content', '')}"
        for item in context
    )
    prompt = f"""Answer the user's question using only the uploaded document passages below.
If the passages do not contain the answer, say so. Do not invent facts.
Write a concise, clear Markdown answer and cite source filenames for factual claims.

Question: {user_query}

Passages:
{context_str}"""
    try:
        async with asyncio.timeout(15):
            response = await llm.ainvoke([HumanMessage(content=prompt)])
        return {"analysis": extract_text(response.content)}
    except TimeoutError:
        logger.warning("Gemini answer timed out; returning retrieved passages")
    except Exception as exc:
        if not any(code in str(exc) for code in ("429", "503", "504", "RESOURCE_EXHAUSTED", "DEADLINE_EXCEEDED")):
            raise
        logger.warning("Gemini answer unavailable; returning retrieved passages: %s", exc)

    passages = []
    for item in context[:2]:
        source = (item.get("metadata") or {}).get("filename", "Uploaded document")
        excerpt = item.get("content", "").strip()[:700]
        if excerpt:
            passages.append(f"**{source}:** {excerpt}")
    return {
        "analysis": "Gemini could not generate an answer right now. Here are the closest passages from your documents:\n\n"
        + "\n\n".join(passages)
    }

async def report_node(state: AgentState) -> Dict[str, Any]:
    logger.info("--- REPORT AGENT ---")
    return {"report": state.get("analysis", "")}
