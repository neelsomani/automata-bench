# AutomataBench Benchmark Guide

AutomataBench evaluates reversible space-time reconstruction. Each instance
gives a reversible binary 2x2 Margolus block cellular automaton, a toroidal
grid, a time horizon, and a set of revealed cells from its space-time evolution.
The task is to recover the unique initial state whose simulated trace matches
every observation.

## Dataset Splits

All public splits include answers:

```text
sample:      60 rows, 20 easy / 20 medium / 20 hard
public_dev:  300 rows, 100 easy / 100 medium / 100 hard
public_eval: 300 rows, 75 easy / 100 medium / 125 hard
```

Use `sample` for quick inspection, `public_dev` for prompt and solver
development, and `public_eval` for transparent public comparison. Because
answers are public, none of these splits is used for trusted official
leaderboard scoring. The official leaderboard is scored on a separate held-out
evaluation set.

The `public_dev` and `public_eval` splits were checked on 2026-06-24 to have
zero exact-instance overlap and zero `rule_id` overlap.

Each instance reveals a fraction of the full space-time volume as observations.
In the current public v1 splits, `metadata.clue_density` varies by difficulty:
easy rows range from 0.35 to 0.45, medium rows from 0.234375 to 0.25, and hard
rows from 0.1875 to 0.21875. Overall public v1 density ranges from 0.1875 to
0.45.

## JSONL Format

Each row is self-contained. This example is from `sample_easy_000001` with
metadata shortened:

```json
{
  "id": "sample_easy_000001",
  "split": "sample",
  "difficulty": "easy",
  "task": "initial_state_recovery",
  "grid": {"boundary": "torus", "height": 4, "width": 4},
  "time_horizon": 4,
  "rule": {
    "type": "margolus_block_ca",
    "alphabet": [0, 1],
    "block_shape": [2, 2],
    "block_bit_order": ["top_left", "top_right", "bottom_left", "bottom_right"],
    "partition": "alternating_2x2",
    "permutation": [9, 1, 12, 14, 13, 4, 15, 8, 11, 5, 3, 10, 2, 7, 0, 6],
    "rule_id": "90a671c0aab0ed3e"
  },
  "observations": [
    {"t": 0, "x": 0, "y": 0, "value": 0},
    {"t": 0, "x": 1, "y": 0, "value": 1},
    {"t": 0, "x": 2, "y": 0, "value": 0},
    {"t": 0, "x": 0, "y": 1, "value": 0},
    {"t": 0, "x": 0, "y": 2, "value": 1},
    {"t": 0, "x": 1, "y": 3, "value": 1},
    {"t": 1, "x": 2, "y": 1, "value": 0},
    {"t": 1, "x": 3, "y": 1, "value": 0},
    {"t": 1, "x": 1, "y": 2, "value": 1},
    {"t": 1, "x": 2, "y": 2, "value": 1},
    {"t": 1, "x": 1, "y": 3, "value": 0},
    {"t": 1, "x": 2, "y": 3, "value": 0},
    {"t": 2, "x": 0, "y": 0, "value": 0},
    {"t": 2, "x": 1, "y": 0, "value": 1},
    {"t": 2, "x": 2, "y": 0, "value": 1},
    {"t": 2, "x": 1, "y": 1, "value": 0},
    {"t": 2, "x": 2, "y": 2, "value": 0},
    {"t": 3, "x": 0, "y": 0, "value": 1},
    {"t": 3, "x": 2, "y": 0, "value": 0},
    {"t": 3, "x": 0, "y": 1, "value": 1},
    {"t": 3, "x": 0, "y": 2, "value": 0},
    {"t": 3, "x": 0, "y": 3, "value": 0},
    {"t": 3, "x": 1, "y": 3, "value": 0},
    {"t": 4, "x": 2, "y": 0, "value": 1},
    {"t": 4, "x": 3, "y": 0, "value": 1},
    {"t": 4, "x": 2, "y": 1, "value": 1},
    {"t": 4, "x": 3, "y": 1, "value": 0},
    {"t": 4, "x": 1, "y": 2, "value": 1}
  ],
  "answer": {"initial_state": ["0100", "0111", "1000", "1101"]},
  "metadata": {"unique_solution": true, "clue_density": 0.35}
}
```

Coordinates use `x` for column and `y` for row. Initial states are indexed as
`rows[y][x]`.

For each 2x2 block:

```text
block_index = top_left + 2 * top_right + 4 * bottom_left + 8 * bottom_right
```

`rule.permutation[block_index]` gives the output block index, decoded with the
same bit order. At even timesteps, use Margolus offset `(0, 0)`. At odd
timesteps, use offset `(1, 1)`. The grid wraps toroidally.

## Prediction Format

Prediction files are JSONL:

```json
{"id": "sample_easy_000001", "initial_state": ["0100", "0111", "1000", "1101"]}
```

`initial_state` may be row strings or row arrays of `0`/`1` integers.

## Evaluation

Run the scorer locally:

```bash
automata-bench --data-dir data --split public_eval --predictions predictions.jsonl
```

Or pass an explicit file:

```bash
automata-bench --data data/public_eval.jsonl --split public_eval --predictions predictions.jsonl
```

The scorer reports overall accuracy, accuracy by difficulty, invalid output
rate, missing predictions, and per-example results. A prediction is correct if
simulating the submitted initial state forward matches every observation.

Reference solutions can be checked with:

```bash
automata-bench-verify data/public_eval.jsonl
```

This verifies the included reference answers, not model performance.

## Uniqueness

Each public instance has a certified unique initial state. During generation,
the SAT solver finds the reference initial state, then the pipeline blocks that
state and proves the remaining formula UNSAT with Glucose4. Public rows expose
this as `metadata.unique_solution = true` and include SAT-decision metadata.

Because of this uniqueness guarantee, any submitted initial state that satisfies
all observations is the same solution represented by the reference answer.

## Official Leaderboard Policy

Official AutomataBench v1 submissions use the same policy as organizer-run
results:

```text
pass@1
600 seconds per problem
one final initial_state answer per instance
```

The weighted score is a convenience sort key:

```text
0.25 * easy_accuracy + 0.35 * medium_accuracy + 0.40 * hard_accuracy
```

Per-tier accuracy, attempted rate, and timeout rate should be reported beside
the weighted score. The 600 second cap is part of the result; timeout-heavy
models may be undercounted relative to longer-budget evaluations.

Do not publish per-private-instance correctness, predictions, prompts, or model
responses. Public leaderboard artifacts should contain aggregate metrics only.

## Official Submissions

For official leaderboard consideration, contact `data@automatabench.com`.

Include:

- model name and exact version;
- provider;
- evaluation date;
- prompt template;
- decoding and reasoning settings;
- tool or code-use policy;
- total cost estimate, if available;
- aggregate metrics from the scorer, if you ran a public split locally.

Official private-eval runs use the benchmark policy above: pass@1 with a 600
second per-problem cap. Alternative budgets can be reported separately, but they
are not the v1 official score.
