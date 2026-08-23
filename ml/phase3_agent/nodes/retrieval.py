"""Stub Taxonomy & Retrieval Agent node.

Receives the {retained_skills, rejected_context} handoff payload from the
Interviewer node -- structurally the same JSON reserch.md describes flowing
to the Retrieval Agent ("a payload of JSON parameters ... to the Retrieval
Agent"). Real O*NET/ESCO knowledge-graph vector search plugs in here later;
for now it logs the payload and clears it from state.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))  # ml/

from phase3_agent.state import GraphState


def retrieval_node(state: GraphState) -> dict:
    pivot = state["pending_pivot"]
    print(f"[retrieval stub] received handoff: {pivot}")
    return {"pending_pivot": None}
