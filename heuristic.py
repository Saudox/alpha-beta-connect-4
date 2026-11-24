from board import Board, ROWS, COLS, EMPTY, HUMAN, AI

# Scoring weights
SCORE_FOUR = 1000
SCORE_THREE_IMMEDIATE_AI = 50
SCORE_THREE_FLOATING_AI = 20
SCORE_THREE_IMMEDIATE_HUMAN = -55 # heavier negative numbers make the AI prefer blocking a Human threat over creating an equal threat of its own
SCORE_THREE_FLOATING_HUMAN = -22 # same logic as above
SCORE_TWO = 6
SCORE_ONE = 1

# Positional bonus per column (center column 3 is most valuable)
COL_WEIGHTS = (0, 1, 2, 4, 2, 1, 0)


def _score_window(board: Board, cells: tuple[tuple[int, int], ...]) -> int:
    """Evaluate a single 4-cell window (horizontal, vertical, or diagonal)."""
    g = board.grid
    ai_count = 0
    human_count = 0
    empty_cell: tuple[int, int] | None = None

    for r, c in cells:
        val = g[r][c]
        if val == AI:
            ai_count += 1
        elif val == HUMAN:
            human_count += 1
        else:
            empty_cell = (r, c)

    # Mixed window: blocked for both players
    if ai_count > 0 and human_count > 0:
        return 0

    # Completed connected-4s
    if ai_count == 4:
        return SCORE_FOUR
    if human_count == 4:
        return -SCORE_FOUR

    # 3-in-a-row + 1 empty (distinguish immediately playable vs. floating)
    if ai_count == 3 and empty_cell is not None:
        er, ec = empty_cell
        if er == board.next_row[ec]:
            return SCORE_THREE_IMMEDIATE_AI
        return SCORE_THREE_FLOATING_AI

    if human_count == 3 and empty_cell is not None:
        er, ec = empty_cell
        if er == board.next_row[ec]:
            return SCORE_THREE_IMMEDIATE_HUMAN
        return SCORE_THREE_FLOATING_HUMAN

    # 2-in-a-row + 2 empty
    if ai_count == 2:
        return SCORE_TWO
    if human_count == 2:
        return -SCORE_TWO

    # 1-in-a-row + 3 empty (still an unblocked candidate line)
    if ai_count == 1:
        return SCORE_ONE
    if human_count == 1:
        return -SCORE_ONE

    return 0


def evaluate_board(board: Board) -> int:
    """Return heuristic score for the current board.
    Higher = better for AI (MAX); Lower = better for Human (MIN).
    """
    # if board is full, only count exact connected 4s
    if board.is_full():
        human_fours, ai_fours = board.get_scores()
        return (ai_fours - human_fours) * SCORE_FOUR

    score = 0
    g = board.grid

    # 1. Center column control
    for r in range(ROWS):
        for c in range(COLS):
            val = g[r][c]
            if val == AI:
                score += COL_WEIGHTS[c]
            elif val == HUMAN:
                score -= COL_WEIGHTS[c]

    # 2. Horizontal windows (→)
    for r in range(ROWS):
        for c in range(COLS - 3):
            score += _score_window(
                board, ((r, c), (r, c + 1), (r, c + 2), (r, c + 3))
            )

    # 3. Vertical windows (↓)
    for r in range(ROWS - 3):
        for c in range(COLS):
            score += _score_window(
                board, ((r, c), (r + 1, c), (r + 2, c), (r + 3, c))
            )

    # 4. Diagonal down-right windows (\)
    for r in range(ROWS - 3):
        for c in range(COLS - 3):
            score += _score_window(
                board, ((r, c), (r + 1, c + 1), (r + 2, c + 2), (r + 3, c + 3))
            )

    # 5. Diagonal up-right windows (/)
    for r in range(3, ROWS):
        for c in range(COLS - 3):
            score += _score_window(
                board, ((r, c), (r - 1, c + 1), (r - 2, c + 2), (r - 3, c + 3))
            )

    return score