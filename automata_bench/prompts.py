"""Prompt builders for AutomataBench rows."""

from __future__ import annotations

import json
from typing import Any


PROMPT_VERSION = "0.3.0"

SYSTEM_PROMPT = (
    "You solve AutomataBench instances. Output exactly one JSON object and "
    "nothing else. Do not output chain-of-thought, scratch work, markdown, XML "
    "tags, or <think> blocks. The first character of your response must be { "
    "and the last character must be }. Use the key initial_state only."
)


def observation_grids(row: dict[str, Any]) -> list[dict[str, Any]]:
    width = int(row["grid"]["width"])
    height = int(row["grid"]["height"])
    time_horizon = int(row["time_horizon"])
    grids = [[["." for _x in range(width)] for _y in range(height)] for _t in range(time_horizon + 1)]
    for observation in row["observations"]:
        t = int(observation["t"])
        x = int(observation["x"])
        y = int(observation["y"])
        grids[t][y][x] = str(int(observation["value"]))
    return [
        {"t": t, "rows": ["".join(grid_row) for grid_row in grid]}
        for t, grid in enumerate(grids)
        if any(cell != "." for grid_row in grid for cell in grid_row)
    ]


def public_problem(row: dict[str, Any]) -> dict[str, Any]:
    problem = {key: value for key, value in row.items() if key != "answer"}
    problem["observation_grids"] = observation_grids(row)
    problem["output_format"] = {
        "type": "json",
        "schema": {"initial_state": "list of row strings or binary row arrays"},
    }
    return problem


def build_prompt(row: dict[str, Any]) -> str:
    return (
        "Solve this AutomataBench Sparse Reversible Space-Time Completion instance.\n\n"
        "This is an automated benchmark. The parser accepts only a JSON object. "
        "Any response that contains reasoning text, markdown, XML tags, or text "
        "before/after the JSON object is invalid and receives zero credit.\n\n"
        "Output contract:\n"
        "- Think privately, but do not write any reasoning or scratch work.\n"
        "- Return exactly one JSON object with exactly one key: `initial_state`.\n"
        "- Do not use markdown, prose, XML tags, `<think>` blocks, or extra keys.\n"
        "- If you are uncertain, running out of time, or cannot prove the answer, "
        "return your best single `initial_state` guess in JSON instead of explaining.\n"
        "- A wrong JSON guess is still parseable; a non-JSON explanation is invalid.\n"
        "- Your response must start with `{` and end with `}`.\n\n"
        "There is guaranteed to be exactly one valid initial state. Use that "
        "uniqueness guarantee; do not return multiple candidates.\n\n"
        "You are given a binary reversible cellular automaton on a toroidal grid. "
        "Coordinates use x for column and y for row, and states are indexed as "
        "rows[y][x]. Observation time t=0 refers to the initial state. For each "
        "step from t to t+1, apply the 2x2 Margolus block rule to disjoint blocks. "
        "At even t use block offset (0,0); at odd t use block offset (1,1). "
        "The grid wraps around toroidally. For a 2x2 block, encode bits in this "
        "order: top_left + 2*top_right + 4*bottom_left + 8*bottom_right. The rule "
        "permutation maps that input integer to the output block integer, decoded "
        "with the same bit order. The derived observation_grids repeat the same "
        "observations as row strings for easier reading; `.` means unknown.\n\n"
        "Return the unique initial_state that, when simulated forward for the "
        "given time_horizon, matches every observation. The value may be row strings "
        "of 0/1 characters or row arrays of 0/1 integers.\n\n"
        + json.dumps(public_problem(row), indent=2, sort_keys=True)
        + "\n\nReturn now. The next character you output must be `{`, and your final character must be `}`."
    )
