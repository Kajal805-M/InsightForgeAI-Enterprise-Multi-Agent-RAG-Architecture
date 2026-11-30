import asyncio
from types import SimpleNamespace
from unittest.mock import patch

from langchain_core.messages import HumanMessage

from app.agents.graph import create_multi_agent_graph


def test_chat_uses_one_model_call_with_retrieved_context():
    class FakeLLM:
        calls = 0

        async def ainvoke(self, messages):
            self.calls += 1
            assert "Quarterly sales" in messages[0].content
            return SimpleNamespace(content="Sales rose, according to sales.csv.")

    llm = FakeLLM()
    docs = [{"content": "Quarterly sales rose 12%.", "metadata": {"filename": "sales.csv"}}]

    async def run_graph():
        updates = []
        graph = create_multi_agent_graph()
        async for update in graph.astream(
            {"messages": [HumanMessage(content="What happened to sales?")]},
            stream_mode="updates",
        ):
            updates.append(update)
        return updates

    with patch("app.agents.nodes.rag_service.search_context", return_value=docs) as search, \
         patch("app.agents.nodes.get_llm", return_value=llm):
        updates = asyncio.run(run_graph())

    search.assert_called_once_with(query="What happened to sales?", limit=5)
    assert llm.calls == 1
    assert next(update["Report"]["report"] for update in updates if "Report" in update) == "Sales rose, according to sales.csv."


def test_chat_without_retrieved_context_explains_what_to_do():
    async def run_graph():
        graph = create_multi_agent_graph()
        async for update in graph.astream(
            {"messages": [HumanMessage(content="What is in my file?")]},
            stream_mode="updates",
        ):
            if "Report" in update:
                return update["Report"]["report"]

    with patch("app.agents.nodes.rag_service.search_context", return_value=[]), \
         patch("app.agents.nodes.get_llm") as get_llm:
        answer = asyncio.run(run_graph())

    get_llm.assert_not_called()
    assert "Ready" in answer


def test_greeting_does_not_call_embedding_or_answer_model():
    async def run_graph():
        graph = create_multi_agent_graph()
        async for update in graph.astream(
            {"messages": [HumanMessage(content="hello")]},
            stream_mode="updates",
        ):
            if "Report" in update:
                return update["Report"]["report"]

    with patch("app.agents.nodes.rag_service.search_context") as search, \
         patch("app.agents.nodes.get_llm") as get_llm:
        answer = asyncio.run(run_graph())

    search.assert_not_called()
    get_llm.assert_not_called()
    assert "Upload a document" in answer


def test_chat_returns_source_passages_when_gemini_is_unavailable():
    class UnavailableLLM:
        async def ainvoke(self, messages):
            raise RuntimeError("504 DEADLINE_EXCEEDED")

    docs = [{"content": "Quarterly sales rose 12%.", "metadata": {"filename": "sales.csv"}}]

    async def run_graph():
        graph = create_multi_agent_graph()
        async for update in graph.astream(
            {"messages": [HumanMessage(content="What happened to sales?")]},
            stream_mode="updates",
        ):
            if "Report" in update:
                return update["Report"]["report"]

    with patch("app.agents.nodes.rag_service.search_context", return_value=docs), \
         patch("app.agents.nodes.get_llm", return_value=UnavailableLLM()):
        answer = asyncio.run(run_graph())

    assert "Gemini could not generate" in answer
    assert "sales.csv" in answer
    assert "Quarterly sales rose 12%" in answer
