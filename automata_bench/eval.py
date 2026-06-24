"""Command-line evaluator for AutomataBench predictions."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .formats import load_jsonl, load_split
from .metrics import score_predictions


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Score AutomataBench predictions.")
    parser.add_argument("--data-dir", type=Path, default=Path("data"), help="directory containing split JSONL files")
    parser.add_argument("--split", default="sample", help="split name: sample, public_dev, public_eval")
    parser.add_argument("--data", type=Path, default=None, help="explicit dataset JSONL path")
    parser.add_argument("--predictions", type=Path, required=True, help="prediction JSONL with id and initial_state")
    parser.add_argument("--output", type=Path, default=None, help="optional metrics JSON output path")
    parser.add_argument("--model", default=None)
    args = parser.parse_args(argv)

    rows = load_jsonl(args.data) if args.data else load_split(args.data_dir, args.split)
    predictions = load_jsonl(args.predictions)
    metrics = score_predictions(rows, predictions)
    if args.model:
        metrics["model"] = args.model
    metrics["split"] = args.split

    text = json.dumps(metrics, indent=2, sort_keys=True)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

