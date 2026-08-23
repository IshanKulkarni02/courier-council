"""Resumable, append-only JSONL writer for the generated dataset.

Flushes after every record and tracks completed conversation ids in a
sidecar state file, so a killed or rate-limited run can restart with
--resume and skip conversations it already wrote instead of regenerating
everything.
"""

import json
from pathlib import Path


class ResumableJSONLWriter:
    def __init__(self, output_path: Path, state_path: Path):
        self._output_path = output_path
        self._state_path = state_path
        self._output_path.parent.mkdir(parents=True, exist_ok=True)

        self._completed_ids: set[str] = set()
        if self._state_path.exists():
            state = json.loads(self._state_path.read_text(encoding="utf-8"))
            self._completed_ids = set(state["completed_ids"])

    def is_done(self, conversation_id: str) -> bool:
        return conversation_id in self._completed_ids

    def write(self, record: dict) -> None:
        with self._output_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
        self._completed_ids.add(record["id"])
        self._state_path.write_text(
            json.dumps({"completed_ids": sorted(self._completed_ids)}, ensure_ascii=False),
            encoding="utf-8",
        )
