"""Builds fully-specified conversation scenarios before any LLM call.

The tool-call arguments and the synthetic tool-result payload are decided here,
deterministically, from a small hand-authored lookup of career/skill/context
combinations seeded from reserch.md's own worked examples (the Sharp Pivot
Protocol's Software Engineering -> Wind Turbine Technician example, and the
"Zero Clue" sandbox's list of obscure-but-lucrative careers). The model is
never asked to invent these values -- see validators.ConversationAssembler.
"""

import random
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # ml/

from common.schema import CONTEXT_VOCAB, METADATA_VOCAB, SKILL_VOCAB

_VALID_SKILLS = set(SKILL_VOCAB)
_VALID_REJECTED_CONTEXT = set(CONTEXT_VOCAB) | set(METADATA_VOCAB)


@dataclass(frozen=True)
class ScenarioTemplate:
    career_discussed: str
    retained_skills: tuple[str, ...]
    rejected_context: tuple[str, ...]
    lateral_careers: tuple[dict, ...]
    herd_mentality_eligible: bool = False

    def __post_init__(self) -> None:
        assert set(self.retained_skills) <= _VALID_SKILLS, self.retained_skills
        assert set(self.rejected_context) <= _VALID_REJECTED_CONTEXT, self.rejected_context


SCENARIO_TEMPLATES: tuple[ScenarioTemplate, ...] = (
    ScenarioTemplate(
        career_discussed="Software Engineering",
        retained_skills=("complex_problem_solving", "systems_analysis"),
        rejected_context=("sedentary", "screen_heavy"),
        herd_mentality_eligible=True,
        lateral_careers=(
            {
                "title": "Wind Turbine Technician",
                "future_scope_score": 82,
                "summary": "Diagnoses and repairs turbine control systems on-site, often 300 feet up.",
            },
            {
                "title": "Precision Agriculture Technologist",
                "future_scope_score": 78,
                "summary": "Uses drone mapping and sensor data to optimize crop yields in the field.",
            },
        ),
    ),
    ScenarioTemplate(
        career_discussed="Corporate Sales",
        retained_skills=("persuasion", "negotiation"),
        rejected_context=("screen_heavy", "routine_cognitive_tasks"),
        lateral_careers=(
            {
                "title": "Venture Capital Associate",
                "future_scope_score": 85,
                "summary": "Evaluates startup pitches and negotiates deal terms, mostly in live conversations.",
            },
            {
                "title": "Political Campaign Strategist",
                "future_scope_score": 74,
                "summary": "Builds coalitions and pitches messaging strategy to stakeholders in person.",
            },
        ),
    ),
    ScenarioTemplate(
        career_discussed="Human Resources",
        retained_skills=("social_perceptiveness", "emotional_intelligence"),
        rejected_context=("routine_cognitive_tasks", "indoors"),
        lateral_careers=(
            {
                "title": "Organizational Psychologist",
                "future_scope_score": 80,
                "summary": "Diagnoses team dynamics and designs interventions on-site across client offices.",
            },
            {
                "title": "Wilderness Therapy Guide",
                "future_scope_score": 71,
                "summary": "Runs outdoor group therapy expeditions built around trust and communication.",
            },
        ),
    ),
    ScenarioTemplate(
        career_discussed="IT Support",
        retained_skills=("technology_design", "crisis_management"),
        rejected_context=("public_speaking", "indoors"),
        lateral_careers=(
            {
                "title": "Emergency Response Drone Operator",
                "future_scope_score": 79,
                "summary": "Deploys drones for disaster assessment, working from the field, not a help desk.",
            },
            {
                "title": "Field Network Engineer",
                "future_scope_score": 76,
                "summary": "Installs and troubleshoots network infrastructure on-site at remote facilities.",
            },
        ),
    ),
    ScenarioTemplate(
        career_discussed="Management Consulting",
        retained_skills=("strategic_planning", "leadership"),
        rejected_context=("high_stress", "screen_heavy"),
        lateral_careers=(
            {
                "title": "Supply Chain Analytics Lead",
                "future_scope_score": 81,
                "summary": "Optimizes logistics networks with regular plant and warehouse site visits.",
            },
            {
                "title": "Renewable Energy Project Manager",
                "future_scope_score": 83,
                "summary": "Coordinates solar and wind installations on-site from planning to commissioning.",
            },
        ),
    ),
    ScenarioTemplate(
        career_discussed="Accounting",
        retained_skills=("complex_problem_solving", "adaptability"),
        rejected_context=("routine_cognitive_tasks", "sedentary"),
        lateral_careers=(
            {
                "title": "Forensic Accountant, Field Investigations",
                "future_scope_score": 77,
                "summary": "Traces financial fraud through on-site audits and evidence gathering.",
            },
            {
                "title": "Precision Agriculture Technologist",
                "future_scope_score": 78,
                "summary": "Applies quantitative modeling to field sensor data to optimize crop yields.",
            },
        ),
    ),
    ScenarioTemplate(
        career_discussed="Product Management",
        retained_skills=("technology_design", "systems_analysis"),
        rejected_context=("public_speaking", "high_stress"),
        lateral_careers=(
            {
                "title": "UX Researcher",
                "future_scope_score": 84,
                "summary": "Designs and runs user studies to shape product decisions, mostly async and 1:1.",
            },
            {
                "title": "Instructional Designer",
                "future_scope_score": 75,
                "summary": "Builds learning systems and course architecture without live presenting.",
            },
        ),
    ),
    ScenarioTemplate(
        career_discussed="Corporate Law",
        retained_skills=("negotiation", "strategic_planning"),
        rejected_context=("sedentary", "indoors"),
        lateral_careers=(
            {
                "title": "Commercial Real Estate Field Negotiator",
                "future_scope_score": 76,
                "summary": "Negotiates property deals through on-site visits and in-person walkthroughs.",
            },
            {
                "title": "Renewable Energy Site Acquisition Specialist",
                "future_scope_score": 80,
                "summary": "Negotiates land and permitting deals for solar/wind sites, mostly in the field.",
            },
        ),
    ),
    ScenarioTemplate(
        career_discussed="Emergency Management",
        retained_skills=("crisis_management", "adaptability"),
        rejected_context=("high_adrenaline", "outdoors"),
        lateral_careers=(
            {
                "title": "Business Continuity Planner",
                "future_scope_score": 79,
                "summary": "Builds organizational disaster-recovery plans from an office, not a disaster site.",
            },
            {
                "title": "Cybersecurity Incident Responder",
                "future_scope_score": 85,
                "summary": "Handles high-stakes crisis response entirely from a security operations center.",
            },
        ),
    ),
    ScenarioTemplate(
        career_discussed="Freelance App Development",
        retained_skills=("technology_design", "adaptability"),
        rejected_context=("nomad_compatible", "screen_heavy"),
        lateral_careers=(
            {
                "title": "Mechatronics R&D Engineer",
                "future_scope_score": 81,
                "summary": "Builds physical robotics prototypes on a structured in-person lab team.",
            },
            {
                "title": "Live Events Sound Engineer",
                "future_scope_score": 73,
                "summary": "Runs audio systems for live shows as part of a fixed touring or venue crew.",
            },
        ),
    ),
    ScenarioTemplate(
        career_discussed="Government / UPSC Administration",
        retained_skills=("leadership", "persuasion"),
        rejected_context=("routine_cognitive_tasks", "indoors"),
        lateral_careers=(
            {
                "title": "Renewable Energy Policy Field Strategist",
                "future_scope_score": 80,
                "summary": "Shapes and lobbies for energy policy through on-site stakeholder engagement.",
            },
            {
                "title": "Supply Chain Analytics Lead",
                "future_scope_score": 81,
                "summary": "Applies leadership and analysis to logistics networks across live site visits.",
            },
        ),
    ),
    ScenarioTemplate(
        career_discussed="Investment Banking",
        retained_skills=("complex_problem_solving", "strategic_planning"),
        rejected_context=("high_stress", "sedentary"),
        lateral_careers=(
            {
                "title": "FinTech Field Solutions Engineer",
                "future_scope_score": 83,
                "summary": "Deploys financial infrastructure on-site for clients, blending finance and travel.",
            },
            {
                "title": "Green Transition Infrastructure Analyst",
                "future_scope_score": 79,
                "summary": "Models investment cases for renewable projects with regular site inspections.",
            },
        ),
    ),
)


@dataclass(frozen=True)
class ScenarioSpec:
    conversation_id: str
    isolation_pattern: str  # "immediate_isolated" | "vague_then_isolate"
    continues_after_pivot: bool
    includes_herd_mentality_moment: bool
    career_discussed: str
    retained_skills: list[str]
    rejected_context: list[str]
    tool_result_candidates: list[dict] = field(default_factory=list)


class ScenarioSampler:
    def __init__(
        self,
        ratio_vague: float = 0.55,
        continuation_rate: float = 0.8,
        herd_mentality_rate: float = 0.2,
        seed: Optional[int] = None,
    ):
        self._ratio_vague = ratio_vague
        self._continuation_rate = continuation_rate
        self._herd_mentality_rate = herd_mentality_rate
        self._rng = random.Random(seed)

    def sample(self, index: int) -> ScenarioSpec:
        template = self._rng.choice(SCENARIO_TEMPLATES)
        isolation_pattern = (
            "vague_then_isolate" if self._rng.random() < self._ratio_vague else "immediate_isolated"
        )
        continues = self._rng.random() < self._continuation_rate
        includes_herd_mentality = (
            template.herd_mentality_eligible and self._rng.random() < self._herd_mentality_rate
        )
        candidates = [dict(c) for c in template.lateral_careers] if continues else []

        return ScenarioSpec(
            conversation_id=f"conv_{index:06d}",
            isolation_pattern=isolation_pattern,
            continues_after_pivot=continues,
            includes_herd_mentality_moment=includes_herd_mentality,
            career_discussed=template.career_discussed,
            retained_skills=list(template.retained_skills),
            rejected_context=list(template.rejected_context),
            tool_result_candidates=candidates,
        )
