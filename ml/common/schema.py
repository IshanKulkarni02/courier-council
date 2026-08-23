"""Shared tool schema and controlled vocabulary for execute_sharp_pivot.

The vocabulary is drawn from reserch.md: SKILL_VOCAB from the non-academic
questioning matrix and the vector-subtraction discussion (Worker Requirements,
O*NET Domain 2); CONTEXT_VOCAB from the Occupational Requirements work-context
attributes (O*NET Domain 4); METADATA_VOCAB from the custom metadata tagging
layer. TOOL_JSON_SCHEMA follows the standard OpenAI function-calling shape,
since that's what Qwen2.5 was pretrained on and what ChatOllama.bind_tools()
expects -- using one schema convention end-to-end (training data, Phase 2's
tokenizer setup, Phase 3's binding) maximizes zero-shot tool-call reliability.
"""

import json

from pydantic import BaseModel, field_validator

TOOL_NAME = "execute_sharp_pivot"

SKILL_VOCAB = [
    "complex_problem_solving",
    "systems_analysis",
    "persuasion",
    "negotiation",
    "technology_design",
    "social_perceptiveness",
    "leadership",
    "emotional_intelligence",
    "strategic_planning",
    "crisis_management",
    "adaptability",
]

CONTEXT_VOCAB = [
    "indoors",
    "sedentary",
    "screen_heavy",
    "outdoors",
    "high_stress",
    "routine_cognitive_tasks",
    "routine_manual_tasks",
    "public_speaking",
]

METADATA_VOCAB = [
    "introvert_safe",
    "high_adrenaline",
    "nomad_compatible",
    "low_math_high_logic",
]

REJECTED_CONTEXT_VOCAB = CONTEXT_VOCAB + METADATA_VOCAB

TOOL_JSON_SCHEMA = {
    "type": "function",
    "function": {
        "name": TOOL_NAME,
        "description": (
            "Trigger a lateral career pivot: hand off the skills the user wants "
            "to keep and the work context/environment they're rejecting to the "
            "Retrieval Agent, which finds a career using the same skills in a "
            "different environment."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "retained_skills": {
                    "type": "array",
                    "items": {"type": "string", "enum": SKILL_VOCAB},
                    "description": "Core skills or traits the user wants to keep using.",
                },
                "rejected_context": {
                    "type": "array",
                    "items": {"type": "string", "enum": REJECTED_CONTEXT_VOCAB},
                    "description": "Work context or environment attributes the user is rejecting.",
                },
            },
            "required": ["retained_skills", "rejected_context"],
        },
    },
}


def render_tool_definition_text() -> str:
    return "Available tools:\n" + json.dumps(TOOL_JSON_SCHEMA, indent=2)


def _validate_vocab(values: list[str], vocab: list[str], field_name: str) -> list[str]:
    if not values:
        raise ValueError(f"{field_name} must be non-empty")
    if len(values) != len(set(values)):
        raise ValueError(f"{field_name} contains duplicate values")
    invalid = sorted(set(values) - set(vocab))
    if invalid:
        raise ValueError(
            f"{field_name} contains values outside the controlled vocabulary: {invalid}"
        )
    return values


class ToolCallArgs(BaseModel):
    retained_skills: list[str]
    rejected_context: list[str]

    @field_validator("retained_skills")
    @classmethod
    def _check_retained_skills(cls, v: list[str]) -> list[str]:
        return _validate_vocab(v, SKILL_VOCAB, "retained_skills")

    @field_validator("rejected_context")
    @classmethod
    def _check_rejected_context(cls, v: list[str]) -> list[str]:
        return _validate_vocab(v, REJECTED_CONTEXT_VOCAB, "rejected_context")
