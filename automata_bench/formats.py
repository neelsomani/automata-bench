"""JSONL helpers and prediction parsing for AutomataBench."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, separators=(",", ":"), sort_keys=True))
            handle.write("\n")


def load_split(data_dir: Path, split: str) -> list[dict[str, Any]]:
    split_file = data_dir / f"{split}.jsonl"
    if split_file.exists():
        return load_jsonl(split_file)

    split_dir = data_dir / split
    if split_dir.exists():
        rows: list[dict[str, Any]] = []
        for path in sorted(split_dir.glob("*.jsonl")):
            rows.extend(load_jsonl(path))
        return rows

    raise FileNotFoundError(f"could not find split {split!r} under {data_dir}")


def prediction_answer(prediction: dict[str, Any]) -> Any:
    if "answer" in prediction:
        return prediction["answer"]
    if "initial_state" in prediction:
        return {"initial_state": prediction["initial_state"]}
    if "output" in prediction and isinstance(prediction["output"], dict):
        return prediction["output"]
    raise ValueError("prediction must contain answer, initial_state, or output")

