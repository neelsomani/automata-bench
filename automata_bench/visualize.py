"""HTML visualization for AutomataBench rows."""

from __future__ import annotations

import argparse
import html
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from .formats import load_jsonl
from .verifier import normalize_initial_state, step


def select_row(rows: list[dict[str, Any]], row_id: str | None, index: int) -> dict[str, Any]:
    if row_id is not None:
        for row in rows:
            if row.get("id") == row_id:
                return row
        raise SystemExit(f"row id not found: {row_id}")
    if index < 0 or index >= len(rows):
        raise SystemExit(f"row index {index} out of range for {len(rows)} rows")
    return rows[index]


def trace_from_answer(row: dict[str, Any]) -> list[list[list[int]]] | None:
    answer = row.get("answer")
    if not answer:
        return None
    state = normalize_initial_state(answer)
    trace = [state]
    for t in range(int(row["time_horizon"])):
        state = step(row["rule"], state, parity=t % 2)
        trace.append(state)
    return trace


def observation_map(row: dict[str, Any]) -> dict[int, dict[tuple[int, int], int]]:
    by_time: dict[int, dict[tuple[int, int], int]] = defaultdict(dict)
    for observation in row["observations"]:
        by_time[int(observation["t"])][
            (int(observation["x"]), int(observation["y"]))
        ] = int(observation["value"])
    return by_time


def time_list(row: dict[str, Any], mode: str) -> list[int]:
    time_horizon = int(row["time_horizon"])
    if mode == "all":
        return list(range(time_horizon + 1))
    observed = sorted({int(observation["t"]) for observation in row["observations"]})
    return observed


def render_panel(
    *,
    row: dict[str, Any],
    t: int,
    observations: dict[tuple[int, int], int],
    trace: list[list[list[int]]] | None,
    cell_size: int,
) -> str:
    width = int(row["grid"]["width"])
    height = int(row["grid"]["height"])
    svg_width = width * cell_size
    svg_height = height * cell_size
    parts = [
        f'<section class="panel"><h2>t={t}</h2>',
        f'<svg width="{svg_width}" height="{svg_height}" viewBox="0 0 {svg_width} {svg_height}" role="img">',
    ]
    for y in range(height):
        for x in range(width):
            observed_value = observations.get((x, y))
            if trace is not None:
                value = trace[t][y][x]
                fill = "#111827" if value else "#ffffff"
                stroke = "#10b981" if observed_value is not None else "#d1d5db"
                stroke_width = 2 if observed_value is not None else 1
            elif observed_value is None:
                fill = "#f3f4f6"
                stroke = "#d1d5db"
                stroke_width = 1
            else:
                fill = "#111827" if observed_value else "#ffffff"
                stroke = "#2563eb"
                stroke_width = 2
            parts.append(
                f'<rect x="{x * cell_size}" y="{y * cell_size}" width="{cell_size}" '
                f'height="{cell_size}" fill="{fill}" stroke="{stroke}" '
                f'stroke-width="{stroke_width}" />'
            )
    parts.append("</svg></section>")
    return "\n".join(parts)


def render_html(row: dict[str, Any], *, show_answer: bool, times: str, cell_size: int) -> str:
    observations_by_time = observation_map(row)
    trace = trace_from_answer(row) if show_answer else None
    selected_times = time_list(row, times)
    panels = [
        render_panel(
            row=row,
            t=t,
            observations=observations_by_time.get(t, {}),
            trace=trace,
            cell_size=cell_size,
        )
        for t in selected_times
    ]
    difficulty = html.escape(str(row.get("difficulty", "unknown")))
    row_id = html.escape(str(row.get("id", "<unknown>")))
    track = html.escape(str(row.get("metadata", {}).get("generation_track", "unknown")))
    width = int(row["grid"]["width"])
    height = int(row["grid"]["height"])
    horizon = int(row["time_horizon"])
    clue_count = len(row["observations"])
    mode = "answer trace with observed clues outlined" if show_answer else "observed clues only"
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>AutomataBench {row_id}</title>
  <style>
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      margin: 24px;
      color: #111827;
      background: #ffffff;
    }}
    header {{
      max-width: 960px;
      margin-bottom: 20px;
    }}
    .meta {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin: 12px 0;
    }}
    .pill {{
      border: 1px solid #d1d5db;
      border-radius: 6px;
      padding: 4px 8px;
      background: #f9fafb;
      font-size: 13px;
    }}
    .legend {{
      display: flex;
      gap: 14px;
      align-items: center;
      font-size: 13px;
      color: #374151;
    }}
    .swatch {{
      display: inline-block;
      width: 14px;
      height: 14px;
      border: 1px solid #9ca3af;
      vertical-align: -2px;
      margin-right: 4px;
    }}
    .trace {{
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax({max(160, width * cell_size)}px, 1fr));
      gap: 18px;
    }}
    .panel {{
      break-inside: avoid;
    }}
    h1 {{
      margin: 0 0 8px;
      font-size: 24px;
    }}
    h2 {{
      margin: 0 0 6px;
      font-size: 14px;
      font-weight: 650;
    }}
    svg {{
      display: block;
      background: #f3f4f6;
    }}
  </style>
</head>
<body>
  <header>
    <h1>{row_id}</h1>
    <div class="meta">
      <span class="pill">difficulty: {difficulty}</span>
      <span class="pill">track: {track}</span>
      <span class="pill">grid: {width}x{height}</span>
      <span class="pill">T: {horizon}</span>
      <span class="pill">observations: {clue_count}</span>
      <span class="pill">mode: {mode}</span>
    </div>
    <div class="legend">
      <span><span class="swatch" style="background:#111827"></span>1</span>
      <span><span class="swatch" style="background:#ffffff"></span>0</span>
      <span><span class="swatch" style="background:#f3f4f6"></span>unknown</span>
      <span><span class="swatch" style="background:#ffffff;border:2px solid #2563eb"></span>observed</span>
      <span><span class="swatch" style="background:#ffffff;border:2px solid #10b981"></span>observed over answer trace</span>
    </div>
  </header>
  <main class="trace">
    {"".join(panels)}
  </main>
</body>
</html>
"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Render an AutomataBench row as standalone HTML.")
    parser.add_argument("--data", type=Path, required=True, help="JSONL split file")
    parser.add_argument("--id", default=None, help="row id to render")
    parser.add_argument("--index", type=int, default=0, help="row index if --id is omitted")
    parser.add_argument("--out", type=Path, required=True, help="output HTML path")
    parser.add_argument("--show-answer", action="store_true", help="render full answer trace when answer is present")
    parser.add_argument("--times", choices=["observed", "all"], default="all")
    parser.add_argument("--cell-size", type=int, default=18)
    args = parser.parse_args(argv)

    rows = load_jsonl(args.data)
    row = select_row(rows, args.id, args.index)
    html_text = render_html(row, show_answer=args.show_answer, times=args.times, cell_size=args.cell_size)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(html_text, encoding="utf-8")
    print(args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
