"""Canonical ChatML renderer shared by Phase 1 (data generation) and Phase 2
(training).

Qwen2.5(-Coder) natively uses ChatML, so that's the format for the whole
pipeline. Tool-call turns render as a pure <tool_call>{json}</tool_call> block
with no prose mixed in, and tool-result turns as <tool_response>{json}
</tool_response> -- Qwen2.5's own tool-calling convention, and the same
convention Phase 3's parser looks for. Rendering is plain Python string logic
rather than tokenizer.apply_chat_template, so Phase 1 (CPU, no GPU) and Phase 2
(GPU, a different machine) produce byte-identical training strings regardless
of what chat template ships with the checkpoint.
"""

import json

IM_START = "<|im_start|>"
IM_END = "<|im_end|>"


def _render_tool_calls(tool_calls: list[dict]) -> str:
    blocks = []
    for call in tool_calls:
        fn = call["function"]
        payload = {"name": fn["name"], "arguments": fn["arguments"]}
        blocks.append(f"<tool_call>\n{json.dumps(payload, ensure_ascii=False)}\n</tool_call>")
    return "\n".join(blocks)


def render_message(message: dict) -> str:
    role = message["role"]
    if role == "assistant" and message.get("tool_calls"):
        body = _render_tool_calls(message["tool_calls"])
    elif role == "tool":
        body = f"<tool_response>\n{message['content']}\n</tool_response>"
    else:
        body = message["content"]
    return f"{IM_START}{role}\n{body}{IM_END}\n"


def render_chatml(messages: list[dict]) -> str:
    return "".join(render_message(m) for m in messages)
