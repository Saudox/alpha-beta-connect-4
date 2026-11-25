"""
main.py
-------
Console interface for Human vs. Computer Connect 4 using Minimax with
Alpha-Beta pruning. Plays until all 42 cells are full and determines the
winner by total connected-fours.
"""

from __future__ import annotations

from typing import Optional

from board import AI, COLS, EMPTY, HUMAN, ROWS, Board
from heuristic import evaluate_board
from minimax import MinimaxAgent
from tree_printer import count_tree_stats, print_tree


def render_board(
    board: Board,
    human_color: str,
    ai_color: str,
    last_move: Optional[tuple[int, int]] = None,
) -> None:
    """Print the 6x7 Connect 4 board, live scores, and current heuristic score."""
    human_fours, ai_fours = board.get_scores()
    current_h = evaluate_board(board)

    print()
    print("=" * 50)
    print(f"  Discs: {board.pieces_count}/{ROWS * COLS}   |   Current Board Heuristic: {current_h:+d}")
    print(
        f"  Connected-4s  ->  Human (X - {human_color}): {human_fours}   |   "
        f"AI (O - {ai_color}): {ai_fours}"
    )
    print("=" * 50)

    # Column header
    col_header = "  " + " ".join(f" {c} " for c in range(COLS))
    border = " +" + "---+" * COLS
    print(col_header)
    print(border)

    for r in range(ROWS):
        row_cells: list[str] = []
        for c in range(COLS):
            val = board.grid[r][c]
            is_last = last_move == (r, c)
            if val == HUMAN:
                cell = "[X]" if is_last else " X "
            elif val == AI:
                cell = "[O]" if is_last else " O "
            else:
                cell = " . "
            row_cells.append(cell)
        print(" |" + "|".join(row_cells) + "|")
        print(border)

    print(col_header)
    print()


def prompt_depth() -> int:
    """Prompt the user for search depth K >= 1."""
    while True:
        raw = input("Enter Minimax search depth K (integer >= 1, e.g. 3 or 4): ").strip()
        try:
            k = int(raw)
            if k < 1:
                print("  K must be at least 1. Please try again.")
                continue
            if k >= 6:
                print(
                    f"  Note: K={k} expands a large tree and prints every node to console."
                )
            return k
        except ValueError:
            print("  Invalid integer. Please enter a whole number >= 1.")


def prompt_color() -> tuple[str, str]:
    """Allow the human player to choose Red or Yellow."""
    while True:
        choice = input("Choose your color — [R]ed or [Y]ellow (default R): ").strip().lower()
        if choice in ("", "r", "red"):
            return "Red", "Yellow"
        if choice in ("y", "yellow"):
            return "Yellow", "Red"
        print("  Please enter 'R' for Red or 'Y' for Yellow.")


def prompt_first_player() -> int:
    """Ask whether Human or AI plays first."""
    while True:
        choice = input("Who plays first? [H]uman or [A]I (default H): ").strip().lower()
        if choice in ("", "h", "human"):
            return HUMAN
        if choice in ("a", "ai", "computer"):
            return AI
        print("  Please enter 'H' for Human or 'A' for AI.")


def prompt_human_move(board: Board) -> Optional[int]:
    """Read and validate a column number from the human player (or 'q' to quit)."""
    valid_cols = sorted(board.get_valid_columns())
    while True:
        raw = input(f"Your turn! Drop disc in column {valid_cols} (or 'q' to quit): ").strip().lower()
        if raw in ("q", "quit", "exit"):
            return None
        try:
            col = int(raw)
        except ValueError:
            print(f"  Invalid input. Enter a column number from {valid_cols}.")
            continue

        if not board.is_valid_column(col):
            if 0 <= col < COLS:
                print(f"  Column {col} is full. Choose from {valid_cols}.")
            else:
                print(f"  Column out of range. Choose from {valid_cols}.")
            continue

        return col


def play_game() -> None:
    """Run one complete Human vs. AI Connect 4 session until the board is full."""
    print("\n" + "#" * 56)
    print("   CONNECT 4 AI AGENT (Minimax + Alpha-Beta Pruning)")
    print("#" * 56)
    print("Rules: Play continues until all 42 cells are full.")
    print("Winner: Player with the highest total connected-fours.\n")

    k = prompt_depth()
    human_color, ai_color = prompt_color()
    current_turn = prompt_first_player()

    board = Board()
    agent = MinimaxAgent(max_depth=k)
    last_move: Optional[tuple[int, int]] = None
    ai_turn_number = 0

    render_board(board, human_color, ai_color, last_move)

    while not board.is_full():
        if current_turn == HUMAN:
            col = prompt_human_move(board)
            if col is None:
                print("\nGame aborted by user.")
                return
            row = board.drop_disc(col, HUMAN)
            last_move = (row, col)
            print(f"\nHuman (X) dropped in column {col} (row {row}).")
            render_board(board, human_color, ai_color, last_move)
            current_turn = AI
        else:
            ai_turn_number += 1
            print(f"AI (O) is thinking (K={k})...")
            best_col, root, stats = agent.choose_move(board)
            tree_stats = count_tree_stats(root)

            print("\n" + "-" * 56)
            print(f"AI TURN #{ai_turn_number} — MINIMAX + ALPHA-BETA TREE (K={k})")
            print(
                f"  Chosen Column : {best_col}\n"
                f"  Best Score    : {stats['best_score']}\n"
                f"  Nodes Expanded: {stats['nodes_expanded']} "
                f"(Leaves Evaluated: {tree_stats['leaf_nodes']})\n"
                f"  Pruned Moves  : {tree_stats['pruned_branches']} "
                f"(across {tree_stats['cutoff_events']} cutoff(s))\n"
                f"  Time Taken    : {stats['time_sec']:.5f} s"
            )
            print("-" * 56)
            print_tree(root, best_col=best_col)
            print("-" * 56)

            row = board.drop_disc(best_col, AI)
            last_move = (row, best_col)
            print(
                f"\nAI (O) dropped in column {best_col} (row {row}) | "
                f"Board Heuristic After Move: {evaluate_board(board):+d}"
            )
            render_board(board, human_color, ai_color, last_move)
            current_turn = HUMAN

    # Final score tally once all 42 slots are filled
    human_fours, ai_fours = board.get_scores()
    print("=" * 50)
    print("                  GAME OVER!")
    print("=" * 50)
    print(f"  Final Connected-4s — Human (X - {human_color}): {human_fours}")
    print(f"  Final Connected-4s — AI    (O - {ai_color}): {ai_fours}")
    if human_fours > ai_fours:
        print("  Result: HUMAN WINS!")
    elif ai_fours > human_fours:
        print("  Result: AI WINS!")
    else:
        print("  Result: IT'S A DRAW!")
    print("=" * 50 + "\n")


def main() -> None:
    """Entry point with optional replay loop."""
    while True:
        play_game()
        again = input("Play another game? [y/N]: ").strip().lower()
        if again not in ("y", "yes"):
            print("Goodbye!")
            break


if __name__ == "__main__":
    main()