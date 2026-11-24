from __future__ import annotations

ROWS = 6
COLS = 7

EMPTY = 0
HUMAN = 1
AI = 2

# start from the middle for better alpha-beta pruning
COLUMN_ORDER = (3, 2, 4, 1, 5, 0, 6)


class Board:
    def __init__(self) -> None:
        # grid[0] is top row, grid[5] is bottom row
        self.grid: list[list[int]] = [[EMPTY] * COLS for _ in range(ROWS)]

        # next_row[c] stores the row index where the next disc in column c will drop to
        self.next_row: list[int] = [ROWS - 1] * COLS

        self.pieces_count: int = 0

    def is_valid_column(self, col: int) -> bool:
        return 0 <= col < COLS and self.next_row[col] >= 0

    def get_valid_columns(self) -> list[int]:
        return [c for c in COLUMN_ORDER if self.next_row[c] >= 0]

    def drop_disc(self, col: int, player: int) -> int:
        # returns the row it landed on for that column
        if not self.is_valid_column(col):
            raise ValueError(f"Column {col} is invalid or full.")

        row = self.next_row[col]
        self.grid[row][col] = player
        self.next_row[col] -= 1
        self.pieces_count += 1
        return row

    def undo_disc(self, col: int) -> None:
        # for backtracking in minimax recursion
        if not (0 <= col < COLS):
            raise ValueError(f"Column {col} is out of bounds.")

        row = self.next_row[col] + 1
        if row >= ROWS:
            raise ValueError(f"Column {col} is already empty, cannot undo.")

        self.grid[row][col] = EMPTY
        self.next_row[col] = row
        self.pieces_count -= 1

    def is_full(self) -> bool:
        return self.pieces_count == ROWS * COLS

    def count_fours(self, player: int) -> int:
        count = 0
        g = self.grid

        # 1. Horizontal (→)
        for r in range(ROWS):
            for c in range(COLS - 3):
                if (
                    g[r][c] == player
                    and g[r][c + 1] == player
                    and g[r][c + 2] == player
                    and g[r][c + 3] == player
                ):
                    count += 1

        # 2. Vertical (↓)
        for r in range(ROWS - 3):
            for c in range(COLS):
                if (
                    g[r][c] == player
                    and g[r + 1][c] == player
                    and g[r + 2][c] == player
                    and g[r + 3][c] == player
                ):
                    count += 1

        # 3. Diagonal down-right (\)
        for r in range(ROWS - 3):
            for c in range(COLS - 3):
                if (
                    g[r][c] == player
                    and g[r + 1][c + 1] == player
                    and g[r + 2][c + 2] == player
                    and g[r + 3][c + 3] == player
                ):
                    count += 1

        # 4. Diagonal up-right (/)
        for r in range(3, ROWS):
            for c in range(COLS - 3):
                if (
                    g[r][c] == player
                    and g[r - 1][c + 1] == player
                    and g[r - 2][c + 2] == player
                    and g[r - 3][c + 3] == player
                ):
                    count += 1

        return count

    def get_scores(self) -> tuple[int, int]:
        return self.count_fours(HUMAN), self.count_fours(AI)

    def copy(self) -> Board:
        clone = Board()
        clone.grid = [row[:] for row in self.grid]
        clone.next_row = self.next_row[:]
        clone.pieces_count = self.pieces_count
        return clone