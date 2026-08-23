"""Validates the local model's generated turns and deterministically assembles
the final training record.

The tool-call message and the tool-result message are always built from the
ScenarioSpec, never taken from the model's text -- the model only ever
supplies the prose turns. See local_llm_client.INSTRUCTIONS for the contract
it's asked to follow.
"""

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # ml/

from transformers import AutoTokenizer

from common.chatml import render_chatml
from common.persona import NAVIGATOR_SYSTEM_PROMPT
from common.schema import TOOL_NAME, ToolCallArgs, render_tool_definition_text
from phase1_datagen.scenario_sampler import ScenarioSpec

TOKEN_BUDGET = 1800
_TOKENIZER_NAME = "unsloth/Qwen2.5-Coder-1.5B-Instruct"
_JSON_LIKE = re.compile(r"[{}]")

_tokenizer_cache: dict[str, AutoTokenizer] = {}


class ConversationValidationError(ValueError):
    pass


def _get_tokenizer() -> AutoTokenizer:
    if _TOKENIZER_NAME not in _tokenizer_cache:
        _tokenizer_cache[_TOKENIZER_NAME] = AutoTokenizer.from_pretrained(_TOKENIZER_NAME)
    return _tokenizer_cache[_TOKENIZER_NAME]


def _check_alternation(turns: list[dict], expected_first: str) -> None:
    if not turns:
        raise ConversationValidationError("turn list is empty")
    expected = expected_first
    for turn in turns:
        if turn.get("role") != expected:
            raise ConversationValidationError(f"expected role {expected!r}, got {turn.get('role')!r}")
        if not isinstance(turn.get("content"), str) or not turn["content"].strip():
            raise ConversationValidationError("turn content must be a non-empty string")
        expected = "user" if expected == "assistant" else "assistant"


def _check_no_json_leak(turn: dict) -> None:
    if _JSON_LIKE.search(turn["content"]):
        raise ConversationValidationError(
            "assistant turn appears to contain JSON/braces -- the model must never write "
            "the tool call itself"
        )


class ConversationAssembler:
    def __init__(self, spec: ScenarioSpec):
        self._spec = spec

    def assemble(self, generated: dict) -> dict:
        pre_turns = generated.get("pre_tool_turns", [])
        post_turns = generated.get("post_tool_turns", [])

        _check_alternation(pre_turns, expected_first="assistant")
        if len(pre_turns) < 4:
            raise ConversationValidationError("pre_tool_turns is too short")
        if pre_turns[-1]["role"] != "user":
            raise ConversationValidationError("pre_tool_turns must end on a user message")

        if self._spec.isolation_pattern == "vague_then_isolate":
            clarification_turn = pre_turns[-2]
            if clarification_turn["role"] != "assistant" or "?" not in clarification_turn["content"]:
                raise ConversationValidationError(
                    "vague_then_isolate conversations must have an isolating question "
                    "immediately before the final user message"
                )

        for turn in pre_turns:
            if turn["role"] == "assistant":
                _check_no_json_leak(turn)

        tool_call_args = ToolCallArgs(
            retained_skills=self._spec.retained_skills,
            rejected_context=self._spec.rejected_context,
        )

        messages: list[dict] = [{"role": "system", "content": self._system_content()}]
        messages.extend(pre_turns)
        messages.append(self._tool_call_message(tool_call_args))

        if self._spec.continues_after_pivot:
            if not post_turns:
                raise ConversationValidationError(
                    "continues_after_pivot is set but post_tool_turns is empty"
                )
            _check_alternation(post_turns, expected_first="assistant")
            for turn in post_turns:
                if turn["role"] == "assistant":
                    _check_no_json_leak(turn)
            messages.append(self._tool_result_message())
            messages.extend(post_turns)
        elif post_turns:
            raise ConversationValidationError(
                "continues_after_pivot is False but post_tool_turns is non-empty"
            )

        self._check_token_budget(messages)

        return {
            "id": self._spec.conversation_id,
            "pattern": self._spec.isolation_pattern,
            "continues_after_pivot": self._spec.continues_after_pivot,
            "career_discussed": self._spec.career_discussed,
            "messages": messages,
            "metadata": {
                "turn_count": len(messages),
                "retained_skills": self._spec.retained_skills,
                "rejected_context": self._spec.rejected_context,
                "includes_herd_mentality_moment": self._spec.includes_herd_mentality_moment,
            },
        }

    def _system_content(self) -> str:
        return f"{NAVIGATOR_SYSTEM_PROMPT}\n\n{render_tool_definition_text()}"

    def _tool_call_message(self, args: ToolCallArgs) -> dict:
        return {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "id": "call_1",
                    "type": "function",
                    "function": {
                        "name": TOOL_NAME,
                        "arguments": {
                            "retained_skills": args.retained_skills,
                            "rejected_context": args.rejected_context,
                        },
                    },
                }
            ],
        }

    def _tool_result_message(self) -> dict:
        return {
            "role": "tool",
            "tool_call_id": "call_1",
            "content": json.dumps({"candidates": self._spec.tool_result_candidates}),
        }

    def _check_token_budget(self, messages: list[dict]) -> None:
        rendered = render_chatml(messages)
        token_count = len(_get_tokenizer().encode(rendered))
        if token_count > TOKEN_BUDGET:
            raise ConversationValidationError(
                f"conversation is {token_count} tokens, exceeds budget of {TOKEN_BUDGET}"
            )
