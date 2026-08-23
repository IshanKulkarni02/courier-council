"""Schema-only execute_sharp_pivot tool.

Per reserch.md, the Interviewer Agent never queries the database directly --
"It does not calculate data or search the database; it communicates." This
tool's body is never invoked; it exists purely so
`.bind_tools([execute_sharp_pivot])` can advertise the OpenAI-format JSON
schema from ml/common/schema.py to ChatOllama. A tool call is a handoff signal
that routes the graph to the `retrieval` node (see graph.py), not an
in-process function execution.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # ml/

from langchain_core.tools import tool

from common.schema import ToolCallArgs


@tool("execute_sharp_pivot", args_schema=ToolCallArgs)
def execute_sharp_pivot(retained_skills: list[str], rejected_context: list[str]) -> str:
    """Hand off the user's retained skills and rejected work context to the Retrieval Agent to find a lateral career pivot."""
    raise NotImplementedError(
        "execute_sharp_pivot is a schema-only tool -- the Interviewer node never "
        "invokes it directly. A tool call routes the graph to the `retrieval` node "
        "instead; see nodes/interviewer.py's extract_sharp_pivot()."
    )
