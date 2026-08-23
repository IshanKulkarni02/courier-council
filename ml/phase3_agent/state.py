"""LangGraph state for the Navigator conversation.

Deliberately minimal and free of hidden globals, so a checkpointer (e.g.
Postgres, per reserch.md's durable-session requirement) can be attached via
`builder.compile(checkpointer=...)` later without touching node logic -- every
node is a pure (state) -> partial_state_update function.
"""

from typing import Annotated, Optional, TypedDict

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class GraphState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    pending_pivot: Optional[dict]
