"""Loads the Phase 1 JSONL dataset, splits train/val stratified by isolation
pattern, and renders each conversation through the shared ChatML renderer for
SFTTrainer.
"""

import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # ml/

from datasets import Dataset

from common.chatml import render_chatml


def load_records(jsonl_path: Path) -> list[dict]:
    records = []
    with jsonl_path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def to_hf_dataset(records: list[dict]) -> Dataset:
    texts = [render_chatml(record["messages"]) for record in records]
    patterns = [record["pattern"] for record in records]
    return Dataset.from_dict({"text": texts, "pattern": patterns})


def train_val_split(
    records: list[dict], val_ratio: float = 0.1, seed: int = 3407
) -> tuple[list[dict], list[dict]]:
    """Stratified split by isolation pattern so both Sharp Pivot patterns
    appear in eval, not just whichever happens to dominate a random split."""
    rng = random.Random(seed)
    by_pattern: dict[str, list[dict]] = {}
    for record in records:
        by_pattern.setdefault(record["pattern"], []).append(record)

    train: list[dict] = []
    val: list[dict] = []
    for pattern_records in by_pattern.values():
        shuffled = pattern_records[:]
        rng.shuffle(shuffled)
        cut = max(1, int(len(shuffled) * val_ratio))
        val.extend(shuffled[:cut])
        train.extend(shuffled[cut:])

    rng.shuffle(train)
    rng.shuffle(val)
    return train, val
