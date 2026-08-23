"""Wraps the Anthropic API to generate the human-visible turns of one training
conversation per ScenarioSpec.

The model is only ever asked to write the prose turns (see INSTRUCTIONS) --
never the tool-call JSON, never the tool-result JSON, and never a "tool" role
message. Those are inserted deterministically by validators.ConversationAssembler
from the ScenarioSpec itself. This is what guarantees zero malformed function
calls or fabricated tool results in the final dataset.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # ml/

from anthropic import Anthropic

from common.persona import NAVIGATOR_SYSTEM_PROMPT
from common.schema import render_tool_definition_text
from phase1_datagen.few_shot_examples import FEW_SHOT_EXAMPLES
from phase1_datagen.scenario_sampler import ScenarioSpec

INSTRUCTIONS = f"""You are generating SYNTHETIC TRAINING DATA for fine-tuning a small language model to play "Navigator," an AI career counselor. You are NOT Navigator yourself right now -- you are a data-writing assistant producing realistic transcripts of conversations Navigator has with students.

Navigator's exact persona and rules of engagement:
---
{NAVIGATOR_SYSTEM_PROMPT}
---

{render_tool_definition_text()}

Your job: write ONLY the human-visible turns (user + assistant prose) of one conversation, following the persona and rules above exactly -- one question per assistant turn, under 4 sentences, no bulleted lists, always end on a low-friction engaging question, never ask "what do you want to be" or "what are your favorite subjects."

You will be given a ScenarioSpec describing what this conversation must arrive at. Follow it exactly:

- "isolation_pattern": "immediate_isolated" means the user's final rejection message must state BOTH the liked skill and the disliked variable clearly in one message -- no clarification question needed. "vague_then_isolate" means the user's first rejection message must be vague (no explicit disliked variable named), Navigator's next turn must be EXACTLY ONE isolating clarification question (no JSON, just a question in Navigator's voice), and only the user's follow-up message may state the isolated variable.
- The last message in "pre_tool_turns" must be a user message that fully isolates the rejected variable, matching "retained_skills" and "rejected_context" in spirit (you do not need to use those exact vocabulary strings verbatim in the user's words -- write natural language, e.g. "screen_heavy" might come out as "stuck staring at a screen all day").
- If "includes_herd_mentality_moment" is true, include one early exchange where the user insists on a traditional path "because it pays well" or similar, and Navigator responds with the Judo-mechanics technique from the persona (accept the premise, pivot toward a future-proof adjacent field) -- this is a separate beat from the eventual Sharp Pivot rejection later in the conversation.
- If "continues_after_pivot" is true, you will also be given "tool_result_candidates" -- a JSON list of 1-2 career options a backend Retrieval Agent found. Write "post_tool_turns": starting with Navigator's reaction, which must validate the user's self-discovery as a win, translate the given candidate(s) into an inspiring pitch (use the given candidate's title/summary -- do not invent a different career), and end on an engaging question. Optionally add one more user reaction + Navigator reply after that for extra depth. If "continues_after_pivot" is false, "post_tool_turns" must be an empty list.
- NEVER write the tool call JSON yourself, and NEVER write a "tool" role message -- both are inserted by the calling code, not you.

Output ONLY a single JSON object, no markdown code fences, no commentary, matching exactly:
{{"pre_tool_turns": [{{"role": "assistant"|"user", "content": "..."}}, ...],
  "post_tool_turns": [{{"role": "assistant"|"user", "content": "..."}}, ...]}}

pre_tool_turns must start with an assistant turn (Navigator opens with a behavioral question) and alternate strictly between assistant and user, ending on the user's isolated-rejection message. Target 6-9 total pre_tool_turns messages. post_tool_turns, when non-empty, must start with an assistant turn and contain 1-3 messages.

Here are worked examples of the expected input/output shape:

{FEW_SHOT_EXAMPLES}
"""


class ClaudeConversationGenerator:
    def __init__(self, model: str = "claude-sonnet-5", max_retries: int = 5, timeout: float = 120.0):
        self._client = Anthropic(max_retries=max_retries).with_options(timeout=timeout)
        self._model = model

    def generate(self, spec: ScenarioSpec) -> dict:
        scenario_payload = {
            "isolation_pattern": spec.isolation_pattern,
            "continues_after_pivot": spec.continues_after_pivot,
            "includes_herd_mentality_moment": spec.includes_herd_mentality_moment,
            "career_discussed": spec.career_discussed,
            "retained_skills": spec.retained_skills,
            "rejected_context": spec.rejected_context,
            "tool_result_candidates": spec.tool_result_candidates,
        }
        response = self._client.messages.create(
            model=self._model,
            max_tokens=1500,
            system=[{"type": "text", "text": INSTRUCTIONS, "cache_control": {"type": "ephemeral"}}],
            messages=[{"role": "user", "content": json.dumps(scenario_payload)}],
        )
        return _parse_json_object(response.content[0].text)


def _parse_json_object(raw_text: str) -> dict:
    text = raw_text.strip()
    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[len("json") :]
    return json.loads(text.strip())
