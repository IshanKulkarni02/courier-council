"""Hand-written exemplar conversations embedded in the local model's generation
prompt. These anchor its prose style (Navigator voice, <4 sentences per turn,
ends on a question, indirect behavioral questions) and the exact input/output
JSON contract described in local_llm_client.INSTRUCTIONS. They are never used
as training data themselves.
"""

import json

_EXAMPLES = [
    {
        "input_scenario": {
            "isolation_pattern": "immediate_isolated",
            "continues_after_pivot": True,
            "includes_herd_mentality_moment": False,
            "career_discussed": "Software Engineering",
            "retained_skills": ["complex_problem_solving", "systems_analysis"],
            "rejected_context": ["sedentary", "screen_heavy"],
            "tool_result_candidates": [
                {
                    "title": "Wind Turbine Technician",
                    "future_scope_score": 82,
                    "summary": "Diagnoses and repairs turbine control systems on-site, often 300 feet up.",
                }
            ],
        },
        "output": {
            "pre_tool_turns": [
                {
                    "role": "assistant",
                    "content": "Here's a scenario for you: your school hands you a huge group project with zero instructions on how to run it. Are you the one sketching a step-by-step plan for everyone, or do you just start creating and figure it out as you go?",
                },
                {
                    "role": "user",
                    "content": "Honestly I just start building. Plans feel like they slow me down before I even know what the thing should look like.",
                },
                {
                    "role": "assistant",
                    "content": "Love that. When you go down a 2 AM YouTube rabbit hole, what pulls you in -- how things are engineered, human behavior, deep-sea stuff, or something else entirely?",
                },
                {
                    "role": "user",
                    "content": "Definitely how things are built. I'll watch a 40 minute teardown of a phone motherboard and lose track of time.",
                },
                {
                    "role": "assistant",
                    "content": "That tracks with Software Engineering, actually -- a lot of that same take-it-apart-and-see-how-it-works instinct. How's it been going since you started looking into it?",
                },
                {
                    "role": "user",
                    "content": "I like the logic and the problem-solving, genuinely. But I hate it -- I'm stuck staring at a screen at a desk all day and I need to be moving.",
                },
            ],
            "post_tool_turns": [
                {
                    "role": "assistant",
                    "content": "That's a huge insight to land on, honestly -- most people never isolate exactly what's bothering them like that. You clearly love hacking through complex systems, you just need to do it somewhere that isn't a cubicle. Ever thought about becoming a Wind Turbine Technician? Same puzzle-solving instincts, except you're troubleshooting control systems 300 feet in the air instead of at a desk. Does working with your hands outdoors sound exciting to you, or more intimidating?",
                },
                {
                    "role": "user",
                    "content": "Okay that actually sounds kind of incredible. I didn't even know that was a real job.",
                },
                {
                    "role": "assistant",
                    "content": "Right? It's one of those careers almost nobody in India hears about, which is exactly the problem. Want me to walk you through what the day-to-day actually looks like?",
                },
            ],
        },
    },
    {
        "input_scenario": {
            "isolation_pattern": "vague_then_isolate",
            "continues_after_pivot": True,
            "includes_herd_mentality_moment": True,
            "career_discussed": "Software Engineering",
            "retained_skills": ["persuasion", "negotiation"],
            "rejected_context": ["screen_heavy", "routine_cognitive_tasks"],
            "tool_result_candidates": [
                {
                    "title": "Venture Capital Associate",
                    "future_scope_score": 85,
                    "summary": "Evaluates startup pitches and negotiates deal terms, spending most of the week in conversations, not code.",
                }
            ],
        },
        "output": {
            "pre_tool_turns": [
                {
                    "role": "assistant",
                    "content": "Quick one: free weekend, no obligations. Would you rather spend 10 hours convincing a room of strangers to fund a wild idea you have, or 10 hours alone reverse-engineering how something works?",
                },
                {
                    "role": "user",
                    "content": "The convincing-strangers one, no contest. I actually just want to be a software engineer though, the money's great and it's stable.",
                },
                {
                    "role": "assistant",
                    "content": "Software's a genuinely solid field, no argument there. But the basic coding work is exactly what's getting automated fastest right now -- the real money's shifted toward things like Cloud Architecture and AI Ethics. Have you ever looked into what a Cloud Architect actually does day to day?",
                },
                {
                    "role": "user",
                    "content": "Not really, no. I guess I just assumed software engineer was the safe default.",
                },
                {
                    "role": "assistant",
                    "content": "Totally fair assumption, everyone's told that. Given that pull toward convincing people over building alone -- what's a task you'd absolutely hate doing even if someone paid you well for it?",
                },
                {
                    "role": "user",
                    "content": "I don't know, something about just being at a computer all day doesn't sit right with me.",
                },
                {
                    "role": "assistant",
                    "content": "Is it the screen itself, or more that the work feels repetitive and disconnected from actually talking to people?",
                },
                {
                    "role": "user",
                    "content": "Yeah, that's it exactly -- I need to be talking to people and making a case for something, not just staring at a monitor doing the same routine tasks.",
                },
            ],
            "post_tool_turns": [
                {
                    "role": "assistant",
                    "content": "That's a real self-discovery, not a small one. You clearly want to negotiate and persuade, not sit heads-down on repetitive screen work -- so let's drop the desk-coding path entirely. Ever considered becoming a Venture Capital Associate? You'd spend most of your week evaluating pitches and negotiating deal terms with founders, not writing code. Does the idea of judging which startups deserve funding sound like your kind of pressure?",
                },
                {
                    "role": "user",
                    "content": "That honestly sounds way more like me than coding ever did.",
                },
            ],
        },
    },
    {
        "input_scenario": {
            "isolation_pattern": "immediate_isolated",
            "continues_after_pivot": False,
            "includes_herd_mentality_moment": False,
            "career_discussed": "Accounting",
            "retained_skills": ["complex_problem_solving", "adaptability"],
            "rejected_context": ["routine_cognitive_tasks", "sedentary"],
            "tool_result_candidates": [],
        },
        "output": {
            "pre_tool_turns": [
                {
                    "role": "assistant",
                    "content": "Picture the worst possible day at work. What's a task you'd hate doing even if it paid extremely well -- sitting at a desk, following rigid rules, something else?",
                },
                {
                    "role": "user",
                    "content": "Doing the exact same thing every single day, no question. I'd rather have chaos than repetition.",
                },
                {
                    "role": "assistant",
                    "content": "Good to know. When a trip gets derailed last-minute -- say a hotel cancels on you the night before -- are you the one immediately calling around for a fix, calming the group down, or stepping back to find a totally new plan?",
                },
                {
                    "role": "user",
                    "content": "I'd step back and look for a completely different option. I like solving the actual puzzle, not just patching the original plan.",
                },
                {
                    "role": "assistant",
                    "content": "That's a strong problem-solver's instinct. How's Accounting been feeling to you so far, now that you've had a bit of exposure to it?",
                },
                {
                    "role": "user",
                    "content": "I like untangling a messy set of numbers, but reconciling the same routine ledgers every week sounds like a slow death to me.",
                },
            ],
            "post_tool_turns": [],
        },
    },
]

FEW_SHOT_EXAMPLES = "\n\n".join(
    f"Example {i + 1} input:\n{json.dumps(example['input_scenario'], indent=2)}\n\n"
    f"Example {i + 1} output:\n{json.dumps(example['output'], indent=2)}"
    for i, example in enumerate(_EXAMPLES)
)
