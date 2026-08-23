"""The Interviewer Agent node -- the only node the user ever talks to.

Communicates only; never queries data directly. When the model emits the
execute_sharp_pivot tool call, this node parses it into `pending_pivot` and
the graph's conditional edge (see ../graph.py) routes to the `retrieval`
node -- the tool call is a handoff signal, not something executed inline
here.
"""

import json
import re
import sys
from pathlib import Path
from typing import Optional

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))  # ml/

from langchain_core.messages import AIMessage, SystemMessage
from langchain_ollama import ChatOllama  # dedicated package, not the deprecated langchain_community path

from common.persona import NAVIGATOR_SYSTEM_PROMPT
from common.schema import TOOL_NAME, ToolCallArgs
from phase3_agent.state import GraphState
from phase3_agent.tools import execute_sharp_pivot

MODEL_NAME = "courier-navigator"
_TOOL_CALL_PATTERN = re.compile(r"<tool_call>\s*(\{.*?\})\s*</tool_call>", re.DOTALL)


def extract_sharp_pivot(message: AIMessage) -> Optional[dict]:
    """Returns a validated {"retained_skills": [...], "rejected_context": [...]}
    dict, or None for a normal conversational turn.

    Checks LangChain's normalized `tool_calls` first, then falls back to
    regex-scanning the raw content for the model's learned <tool_call> tag.
    The regex fallback is the primary reliable path, not a backup: a
    custom-imported GGUF's Modelfile may not have Ollama's structured
    tool-call template wired up, but the fine-tuned model was trained to
    always emit the <tool_call> tag on its own regardless.
    """
    for call in getattr(message, "tool_calls", None) or []:
        if call.get("name") == TOOL_NAME:
            return ToolCallArgs(**call["args"]).model_dump()

    if isinstance(message.content, str):
        match = _TOOL_CALL_PATTERN.search(message.content)
        if match:
            try:
                payload = json.loads(match.group(1))
            except json.JSONDecodeError:
                return None
            if payload.get("name") == TOOL_NAME:
                try:
                    return ToolCallArgs(**payload.get("arguments", {})).model_dump()
                except ValueError:
                    return None

    return None


def interviewer_node(state: GraphState) -> dict:
    model = ChatOllama(model=MODEL_NAME, temperature=0.7).bind_tools([execute_sharp_pivot])
    # System message is prepended fresh on every call: ChatOllama doesn't
    # retain conversation state between invokes, LangGraph's checkpointed
    # `messages` list is the source of truth.
    response = model.invoke([SystemMessage(NAVIGATOR_SYSTEM_PROMPT)] + state["messages"])
    return {"messages": [response], "pending_pivot": extract_sharp_pivot(response)}
