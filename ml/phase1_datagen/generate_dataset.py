#!/usr/bin/env python3
"""Generates the multi-turn Navigator training dataset using a local Ollama model.

No hosted LLM API, no API key -- requires `ollama serve` running locally with
the target model already pulled (default: llama3.1:8b-instruct, sized to fit
comfortably in 16GB of unified memory on Apple Silicon; pass --model to use
something else you have pulled).

Local generation is slower than a hosted API and Ollama serves one request at
a time by default, so budget real wall-clock time for a full run.

Smoke test first:
    ollama pull llama3.1:8b-instruct
    python generate_dataset.py --count 10

Then scale up, resuming if interrupted:
    python generate_dataset.py --count 400 --resume
"""

import argparse
import sys
from pathlib import Path
from typing import Optional

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # ml/

import requests
from tqdm import tqdm

from phase1_datagen.local_llm_client import DEFAULT_HOST, DEFAULT_MODEL, LocalConversationGenerator, OllamaUnavailableError
from phase1_datagen.scenario_sampler import ScenarioSampler
from phase1_datagen.validators import ConversationAssembler, ConversationValidationError
from phase1_datagen.writer import ResumableJSONLWriter


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--count", type=int, default=400, help="number of conversations to generate")
    parser.add_argument("--model", type=str, default=DEFAULT_MODEL, help="Ollama model tag to use as the teacher")
    parser.add_argument("--ollama-host", type=str, default=DEFAULT_HOST)
    parser.add_argument("--ratio-vague", type=float, default=0.55, help="fraction using vague_then_isolate")
    parser.add_argument("--continuation-rate", type=float, default=0.8, help="fraction continuing past the tool call")
    parser.add_argument("--herd-mentality-rate", type=float, default=0.2, help="fraction of eligible scenarios including a herd-mentality beat")
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(__file__).resolve().parent / "data" / "navigator_dataset.jsonl",
    )
    parser.add_argument("--resume", action="store_true", help="continue an interrupted run")
    parser.add_argument("--max-attempts-per-conversation", type=int, default=3)
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if not args.resume and args.output.exists():
        raise SystemExit(
            f"{args.output} already exists. Pass --resume to continue an interrupted run, "
            "or delete/rename it to start fresh."
        )

    try:
        generator = LocalConversationGenerator(model=args.model, host=args.ollama_host)
    except OllamaUnavailableError as exc:
        raise SystemExit(str(exc))

    sampler = ScenarioSampler(
        ratio_vague=args.ratio_vague,
        continuation_rate=args.continuation_rate,
        herd_mentality_rate=args.herd_mentality_rate,
        seed=args.seed,
    )
    state_path = args.output.with_name(args.output.stem + ".generation_state.json")
    writer = ResumableJSONLWriter(args.output, state_path)

    written = 0
    failed = 0
    for i in tqdm(range(args.count), desc="generating conversations"):
        spec = sampler.sample(i)
        if writer.is_done(spec.conversation_id):
            written += 1
            continue

        record = None
        last_error: Optional[Exception] = None
        for _attempt in range(args.max_attempts_per_conversation):
            try:
                generated = generator.generate(spec)
                record = ConversationAssembler(spec).assemble(generated)
                record["metadata"]["generator_model"] = args.model
                break
            except (ConversationValidationError, ValueError, requests.RequestException) as exc:
                last_error = exc
                continue

        if record is None:
            failed += 1
            tqdm.write(f"[skip] {spec.conversation_id}: {last_error}")
            continue

        writer.write(record)
        written += 1

    print(f"Done. {written} conversations written, {failed} skipped after retries.")
    print(f"Output: {args.output}")


if __name__ == "__main__":
    main()
