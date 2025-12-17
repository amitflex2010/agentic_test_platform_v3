
from langgraph.graph import StateGraph, END
from schemas.test_state import TestState
from agents.understanding_agent import understanding_agent
from agents.planning_agent import planning_agent
from agents.execution_agent import execution_agent
from agents.report_agent import report_agent

def build_graph():
    g = StateGraph(TestState)
    g.add_node("Understand", understanding_agent)
    g.add_node("Plan", planning_agent)
    g.add_node("Execute", execution_agent)
    g.add_node("Report", report_agent)

    g.set_entry_point("Understand")
    g.add_edge("Understand", "Plan")
    g.add_edge("Plan", "Execute")
    g.add_edge("Execute", "Report")
    g.add_edge("Report", END)
    return g.compile()
