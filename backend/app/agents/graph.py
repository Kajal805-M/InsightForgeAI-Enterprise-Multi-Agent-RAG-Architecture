from langgraph.graph import StateGraph, END
from app.agents.state import AgentState
from app.agents.nodes import planner_node, retriever_node, analysis_node, report_node


def create_multi_agent_graph():
    """Build the bounded document question-answering workflow."""
    workflow = StateGraph(AgentState)
    workflow.add_node("Planner", planner_node)
    workflow.add_node("Retriever", retriever_node)
    workflow.add_node("Analysis", analysis_node)
    workflow.add_node("Report", report_node)
    workflow.set_entry_point("Planner")
    workflow.add_edge("Planner", "Retriever")
    workflow.add_edge("Retriever", "Analysis")
    workflow.add_edge("Analysis", "Report")
    workflow.add_edge("Report", END)
    return workflow.compile()
