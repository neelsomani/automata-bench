"""Verifier for AutomataBench static reconstruction instances."""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path
from typing import Any, Iterable


def block_bits(value: int) -> list[int]:
    return [(value >> i) & 1 for i in range(4)]


def bits_to_block(bits: Iterable[int]) -> int:
    value = 0
    for index, bit in enumerate(bits):
        value |= (int(bit) & 1) << index
    return value


def normalize_initial_state(value: Any) -> list[list[int]]:
    if isinstance(value, dict):
        value = value.get("initial_state")
    if not isinstance(value, list):
        raise ValueError("initial_state must be a list of row strings or row arrays")

    rows: list[list[int]] = []
    for row in value:
        if isinstance(row, str):
            rows.append([int(char) for char in row.strip()])
        elif isinstance(row, list):
            rows.append([int(cell) for cell in row])
        else:
            raise ValueError("each initial_state row must be a string or list")
    return rows


def step(rule: dict[str, Any], state: list[list[int]], parity: int) -> list[list[int]]:
    permutation = rule["permutation"]
    height = len(state)
    width = len(state[0])
    offset = parity % 2
    next_state = [[0 for _ in range(width)] for _ in range(height)]

    for y in range(offset, height, 2):
        y2 = (y + 1) % height
        for x in range(offset, width, 2):
            x2 = (x + 1) % width
            block = bits_to_block(
                [
                    state[y][x],
                    state[y][x2],
                    state[y2][x],
                    state[y2][x2],
                ]
            )
            out_bits = block_bits(permutation[block])
            next_state[y][x] = out_bits[0]
            next_state[y][x2] = out_bits[1]
            next_state[y2][x] = out_bits[2]
            next_state[y2][x2] = out_bits[3]
    return next_state


def validate_initial_state_shape(row: dict[str, Any], state: list[list[int]]) -> None:
    width = int(row["grid"]["width"])
    height = int(row["grid"]["height"])
    if len(state) != height:
        raise ValueError(f"expected {height} rows, got {len(state)}")
    for index, state_row in enumerate(state):
        if len(state_row) != width:
            raise ValueError(f"expected row {index} to have width {width}, got {len(state_row)}")
        if any(cell not in (0, 1) for cell in state_row):
            raise ValueError("initial_state cells must be binary integers")


def diagnose_initial_state(
    row: dict[str, Any],
    initial_state: Any,
    max_mismatches: int = 5,
) -> dict[str, Any]:
    state = normalize_initial_state(initial_state)
    validate_initial_state_shape(row, state)

    observations_by_time: dict[int, list[dict[str, int]]] = defaultdict(list)
    for observation in row["observations"]:
        observations_by_time[int(observation["t"])].append(observation)

    mismatch_count = 0
    first_mismatches = []
    observations_checked = 0
    for t in range(int(row["time_horizon"]) + 1):
        for observation in observations_by_time.get(t, []):
            observations_checked += 1
            x = int(observation["x"])
            y = int(observation["y"])
            expected = int(observation["value"])
            actual = int(state[y][x])
            if actual != expected:
                mismatch_count += 1
                if len(first_mismatches) < max_mismatches:
                    first_mismatches.append(
                        {
                            "t": t,
                            "x": x,
                            "y": y,
                            "expected": expected,
                            "actual": actual,
                        }
                    )
        if t < int(row["time_horizon"]):
            state = step(row["rule"], state, parity=t % 2)
    return {
        "correct": mismatch_count == 0,
        "observations_checked": observations_checked,
        "observation_mismatches": mismatch_count,
        "first_mismatches": first_mismatches,
    }


def verify_initial_state(row: dict[str, Any], initial_state: Any) -> bool:
    return bool(diagnose_initial_state(row, initial_state)["correct"])


def verify_row_answer(row: dict[str, Any]) -> bool:
    if "answer" not in row:
        raise ValueError(f"row {row.get('id', '<unknown>')} does not include answer")
    return verify_initial_state(row, row["answer"])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify AutomataBench JSONL rows with embedded answers.")
    parser.add_argument("jsonl", type=Path)
    args = parser.parse_args(argv)

    total = 0
    valid = 0
    with args.jsonl.open("r", encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            total += 1
            row = json.loads(line)
            if verify_row_answer(row):
                valid += 1
            else:
                print(f"invalid: {row.get('id', '<unknown>')}")
    print(f"verified {valid}/{total}")
    return 0 if valid == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
