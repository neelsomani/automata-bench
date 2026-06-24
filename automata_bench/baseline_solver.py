"""Simple public baseline that fills unknown initial cells with zero."""

from __future__ import annotations

import argparse
from pathlib import Path

from .formats import load_jsonl, load_split, write_jsonl


def solve_observation_baseline(row: dict) -> dict:
    width = int(row["grid"]["width"])
    height = int(row["grid"]["height"])
    state = [["0" for _ in range(width)] for _ in range(height)]
    for observation in row["observations"]:
        if int(observation["t"]) == 0:
            state[int(observation["y"])][int(observation["x"])] = str(int(observation["value"]))
    return {"id": row["id"], "initial_state": ["".join(state_row) for state_row in state]}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the observation-only AutomataBench baseline.")
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--split", default="sample")
    parser.add_argument("--data", type=Path, default=None)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)

    rows = load_jsonl(args.data) if args.data else load_split(args.data_dir, args.split)
    write_jsonl(args.output, [solve_observation_baseline(row) for row in rows])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
