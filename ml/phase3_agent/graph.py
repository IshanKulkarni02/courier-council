"""Wires the Navigator LangGraph: interviewer -> (retrieval | END).

The conditional edge is the mechanism that turns a tool-call-shaped LLM
output into a graph transition rather than an in-process function call --
that's what satisfies reserch.md's "Interviewer never queries the database
directly" constraint.
"""

import sys
from pathlib import Path
from typing import Literal

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # ml/

from langgraph.graph import END, StateGraph

from phase3_agent.nodes.interviewer import interviewer_node
from phase3_agent.nodes.retrieval import retrieval_node
from phase3_agent.state import GraphState


def route_after_interviewer(state: GraphState) -> Literal["retrieval", "__end__"]:
    return "retrieval" if state.get("pending_pivot") else END


def build_graph():
    builder = StateGraph(GraphState)
    builder.add_node("interviewer", interviewer_node)
    builder.add_node("retrieval", retrieval_node)
    builder.set_entry_point("interviewer")
    builder.add_conditional_edges(
        "interviewer", route_after_interviewer, {"retrieval": "retrieval", END: END}
    )
    # Placeholder: a real pipeline loops back to `interviewer` once retrieval
    # returns results. Left as a straight edge to END until that's built.
    builder.add_edge("retrieval", END)
    return builder.compile()


graph = build_graph()
