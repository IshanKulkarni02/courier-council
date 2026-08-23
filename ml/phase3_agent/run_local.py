#!/usr/bin/env python3
"""Manual CLI chat loop to smoke-test the Phase 2 -> Phase 3 handoff end to end.

Prerequisites:
    ollama create courier-navigator -f ../phase2_finetune/Modelfile
    ollama serve   # if not already running

Run:
    python run_local.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # ml/

from langchain_core.messages import HumanMessage

from phase3_agent.graph import graph


def main() -> None:
    print("Navigator (Ctrl+C to exit)\n")
    state = {"messages": [], "pending_pivot": None}
    while True:
        try:
            user_input = input("you> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not user_input:
            continue

        state["messages"].append(HumanMessage(user_input))
        state = graph.invoke(state)

        if state.get("pending_pivot"):
            print(f"[sharp pivot triggered -> retrieval] {state['pending_pivot']}")
        else:
            last = state["messages"][-1]
            if getattr(last, "content", None):
                print(f"navigator> {last.content}")


if __name__ == "__main__":
    main()
