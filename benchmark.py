"""
benchmark.py
------------
Benchmarks MinimaxAgent (Minimax + Alpha-Beta pruning) across multiple search
depths K on three fixed Connect 4 board positions (Early, Mid, Late game).

Outputs:
  1. Clean Markdown summary table printed to the console (for the report).
  2. CSV file (`benchmark_results.csv`) for plotting time & nodes vs. K.
  3. Sample traceable Minimax trees (`sample_tree_k2.txt`, `sample_tree_k3.txt`)
     with board diagrams and heuristic values included.
"""

from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from typing import Sequence

from board import AI, COLS, HUMAN, ROWS, Board
from heuristic import evaluate_board
from minimax import MinimaxAgent
from tree_printer import count_tree_stats, save_tree_to_file


@dataclass(frozen=True)
class Scenario:
    name: str
    description: str
    moves: tuple[tuple[int, int], ...]  # (col, player) sequence leading to AI's turn


# Three deterministic, legal Connect 4 positions (ending on HUMAN's move -> AI to play)
SCENARIOS: tuple[Scenario, ...] = (
    Scenario(
        name="Early-Game",
        description="5 discs placed — all 7 columns open (maximum branching factor).",
        moves=(
            (3, HUMAN), (3, AI),
            (2, HUMAN), (4, AI),
            (2, HUMAN),
        ),
    ),
    Scenario(
        name="Mid-Game",
        description="19 discs placed — active tactical threats across center columns.",
        moves=(
            (3, HUMAN), (3, AI),
            (2, HUMAN), (4, AI),
            (3, HUMAN), (2, AI),
            (4, HUMAN), (3, AI),
            (1, HUMAN), (5, AI),
            (2, HUMAN), (2, AI),
            (4, HUMAN), (4, AI),
            (5, HUMAN), (1, AI),
            (0, HUMAN), (6, AI),
            (1, HUMAN),
        ),
    ),
    Scenario(
        name="Late-Game",
        description="31 discs placed — columns 2, 3, 4 are full (4 playable columns).",
        moves=(
            (3, HUMAN), (3, AI),
            (2, HUMAN), (4, AI),
            (3, HUMAN), (2, AI),
            (4, HUMAN), (3, AI),
            (1, HUMAN), (5, AI),
            (2, HUMAN), (2, AI),
            (4, HUMAN), (4, AI),
            (5, HUMAN), (1, AI),
            (0, HUMAN), (6, AI),
            (1, HUMAN),
            # Fill center columns 2, 3, 4 and populate flanks
            (3, AI), (3, HUMAN),
            (2, AI), (2, HUMAN),
            (4, AI), (4, HUMAN),
            (1, AI), (5, HUMAN),
            (5, AI), (0, HUMAN),
            (6, AI), (1, HUMAN),
        ),
    ),
)


def build_board(moves: Sequence[tuple[int, int]]) -> Board:
    """Create a Board by replaying a fixed sequence of (col, player) drops."""
    board = Board()
    for col, player in moves:
        board.drop_disc(col, player)
    return board


def board_to_ascii(board: Board) -> str:
    """Render a compact ASCII snapshot of the board for report logs."""
    human_fours, ai_fours = board.get_scores()
    lines = [
        f"Discs: {board.pieces_count}/{ROWS * COLS} | "
        f"Scores -> Human (X): {human_fours}, AI (O): {ai_fours} | "
        f"Static Heuristic: {evaluate_board(board):+d}",
        "  " + " ".join(f" {c} " for c in range(COLS)),
        " +" + "---+" * COLS,
    ]
    for r in range(ROWS):
        cells = []
        for c in range(COLS):
            v = board.grid[r][c]
            cells.append(" X " if v == HUMAN else (" O " if v == AI else " . "))
        lines.append(" |" + "|".join(cells) + "|")
        lines.append(" +" + "---+" * COLS)
    return "\n".join(lines)


def run_benchmarks(
    max_k: int = 6,
    csv_path: str = "benchmark_results.csv",
    save_sample_trees: bool = True,
) -> list[dict]:
    """Execute Alpha-Beta benchmarks across all scenarios and depths 1..max_k."""
    results: list[dict] = []

    print(f"Running Connect 4 Minimax + Alpha-Beta Benchmark (K = 1..{max_k})...\n")

    for scenario in SCENARIOS:
        board = build_board(scenario.moves)
        open_cols = len(board.get_valid_columns())
        print(f"=== {scenario.name} ({board.pieces_count}/42 discs, {open_cols} open cols) ===")
        print(scenario.description)

        for k in range(1, max_k + 1):
            agent = MinimaxAgent(max_depth=k)
            best_col, root, stats = agent.choose_move(board)
            tstats = count_tree_stats(root)
            elapsed = stats["time_sec"]
            nps = stats["nodes_expanded"] / elapsed if elapsed > 0 else 0.0

            row = {
                "scenario": scenario.name,
                "discs": board.pieces_count,
                "open_cols": open_cols,
                "K": k,
                "best_col": best_col,
                "best_score": stats["best_score"],
                "nodes_expanded": stats["nodes_expanded"],
                "leaves_evaluated": tstats["leaf_nodes"],
                "pruned_branches": tstats["pruned_branches"],
                "cutoff_events": tstats["cutoff_events"],
                "time_sec": elapsed,
                "nodes_per_sec": nps,
            }
            results.append(row)

            print(
                f"  K={k} -> col={best_col}, score={stats['best_score']}, "
                f"nodes={stats['nodes_expanded']:,}, leaves={tstats['leaf_nodes']:,}, "
                f"pruned={tstats['pruned_branches']:,}, time={elapsed:.5f}s"
            )

            # Save clean mid-game sample trees at K=2 and K=3 for the report
            if save_sample_trees and scenario.name == "Mid-Game" and k in (2, 3):
                out_file = f"sample_tree_midgame_k{k}.txt"
                header = (
                    f"Connect 4 Sample Minimax + Alpha-Beta Tree\n"
                    f"Scenario      : {scenario.name} ({scenario.description})\n"
                    f"Search Depth K: {k}\n"
                    f"Chosen Column : {best_col}\n"
                    f"Best Score    : {stats['best_score']}\n"
                    f"Nodes Expanded: {stats['nodes_expanded']} "
                    f"(Leaves Evaluated: {tstats['leaf_nodes']})\n"
                    f"Pruned Moves  : {tstats['pruned_branches']} "
                    f"(Cutoffs: {tstats['cutoff_events']})\n"
                    f"Time Taken    : {elapsed:.5f} s\n\n"
                    f"Initial Board State (AI = O to move):\n"
                    f"{board_to_ascii(board)}"
                )
                save_tree_to_file(root, out_file, best_col=best_col, header=header)
                print(f"    [Saved sample tree -> {out_file}]")

        print()

    # Export CSV for charting in the report
    fieldnames = [
        "scenario",
        "discs",
        "open_cols",
        "K",
        "best_col",
        "best_score",
        "nodes_expanded",
        "leaves_evaluated",
        "pruned_branches",
        "cutoff_events",
        "time_sec",
        "nodes_per_sec",
    ]
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in results:
            writer.writerow(
                {
                    **r,
                    "time_sec": f"{r['time_sec']:.6f}",
                    "nodes_per_sec": f"{r['nodes_per_sec']:.1f}",
                }
            )

    print(f"CSV exported to: {csv_path}\n")
    print_markdown_table(results)
    return results


def print_markdown_table(results: list[dict]) -> None:
    """Print a report-ready Markdown table of all benchmark rows."""
    print("### Benchmark Summary Table (Markdown)\n")
    print(
        "| Scenario | K | Best Col | Best Score | Nodes Expanded | "
        "Leaves Evaluated | Pruned Branches | Cutoffs | Time (s) |"
    )
    print("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for r in results:
        print(
            f"| {r['scenario']} | {r['K']} | {r['best_col']} | {r['best_score']} | "
            f"{r['nodes_expanded']:,} | {r['leaves_evaluated']:,} | "
            f"{r['pruned_branches']:,} | {r['cutoff_events']:,} | {r['time_sec']:.5f} |"
        )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Benchmark Connect 4 Minimax + Alpha-Beta pruning across depths K."
    )
    parser.add_argument(
        "--max-k",
        type=int,
        default=6,
        help="Maximum search depth K to benchmark (default: 6).",
    )
    parser.add_argument(
        "--csv",
        type=str,
        default="benchmark_results.csv",
        help="Output CSV filepath (default: benchmark_results.csv).",
    )
    parser.add_argument(
        "--no-samples",
        action="store_true",
        help="Skip saving sample_tree_midgame_k2.txt and sample_tree_midgame_k3.txt.",
    )
    args = parser.parse_args()

    if args.max_k < 1:
        raise SystemExit("--max-k must be >= 1.")

    run_benchmarks(
        max_k=args.max_k,
        csv_path=args.csv,
        save_sample_trees=not args.no_samples,
    )


if __name__ == "__main__":
    main()