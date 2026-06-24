# AutomataBench Public Data

The files in this directory are licensed under CC BY 4.0.

These public splits are intended for inspection, reproducibility, prompt
development, solver development, and public comparison.

The official leaderboard is scored on a separate non-public evaluation set that
is not included in this repository.

Because all public splits include answers, scores on these files are public
practice results, not trusted leaderboard results.

## Splits

- `sample.jsonl`: 60 rows, with 20 easy, 20 medium, and 20 hard instances. This
  is a balanced quick-inspection excerpt from public data.
- `public_dev.jsonl`: 300 rows, with 100 easy, 100 medium, and 100 hard instances.
- `public_eval.jsonl`: 300 rows, with 75 easy, 100 medium, and 125 hard instances.

`public_dev` and `public_eval` were checked on 2026-06-24 to have zero
exact-instance overlap and zero `rule_id` overlap.

Do not add temporary or synthetic rows here.
