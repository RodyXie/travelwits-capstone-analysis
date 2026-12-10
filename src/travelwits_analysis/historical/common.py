"""I/O shared by the original-source workflows."""

import json
from pathlib import Path


def read_jsonl(path: Path) -> list[dict]:
    """Read the original JSONL export without altering identifiers or text."""
    with path.open(encoding="utf-8") as source:
        return [json.loads(line) for line in source if line.strip()]


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def unique_index(rows: list[dict], field: str) -> dict:
    """Reject duplicate keys instead of silently discarding source records."""
    index = {row[field]: row for row in rows}
    if len(index) != len(rows):
        raise ValueError(f"Duplicate {field} values in source records")
    return index
