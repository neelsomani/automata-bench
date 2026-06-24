"""Scoring utilities for AutomataBench predictions."""

from __future__ import annotations

from collections import Counter, defaultdict
from typing import Any

from .formats import prediction_answer
from .verifier import diagnose_initial_state


def score_predictions(rows: list[dict[str, Any]], predictions: list[dict[str, Any]]) -> dict[str, Any]:
    prediction_by_id = {prediction["id"]: prediction for prediction in predictions}
    results = []

    for row in rows:
        row_id = row["id"]
        prediction = prediction_by_id.get(row_id)
        valid_output = prediction is not None
        correct = False
        error = None
        diagnosis = None
        if prediction is None:
            error = "missing_prediction"
        else:
            try:
                diagnosis = diagnose_initial_state(row, prediction_answer(prediction))
                correct = bool(diagnosis["correct"])
            except Exception as exc:  # noqa: BLE001 - surfaced as invalid-output metadata.
                valid_output = False
                error = prediction.get("error") or str(exc)
        result = {
            "id": row_id,
            "split": row.get("split"),
            "difficulty": row.get("difficulty", "unknown"),
            "correct": correct,
            "valid_output": valid_output,
            "error": error,
        }
        if diagnosis is not None and not correct:
            result["diagnosis"] = {
                "observations_checked": diagnosis["observations_checked"],
                "observation_mismatches": diagnosis["observation_mismatches"],
                "first_mismatches": diagnosis["first_mismatches"],
            }
        results.append(result)

    total = len(results)
    correct_count = sum(1 for result in results if result["correct"])
    invalid_count = sum(1 for result in results if not result["valid_output"])
    by_difficulty: dict[str, dict[str, int]] = defaultdict(lambda: {"total": 0, "correct": 0})
    for result in results:
        bucket = by_difficulty[result["difficulty"]]
        bucket["total"] += 1
        bucket["correct"] += int(result["correct"])

    difficulty_accuracy = {
        difficulty: counts["correct"] / counts["total"]
        for difficulty, counts in sorted(by_difficulty.items())
        if counts["total"]
    }
    return {
        "overall_accuracy": correct_count / total if total else 0.0,
        "invalid_output_rate": invalid_count / total if total else 0.0,
        "pass_at_1": correct_count / total if total else 0.0,
        "total": total,
        "correct": correct_count,
        "missing_predictions": Counter(result["error"] for result in results)["missing_prediction"],
        "difficulty_accuracy": difficulty_accuracy,
        "results": results,
    }
