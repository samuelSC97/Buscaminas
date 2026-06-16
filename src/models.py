"""
models.py — Lógica pura del Buscaminas (sin dependencias de GUI).
Implementado con TDD: pruebas escritas antes del código de producción.
"""

from enum import Enum
import random
from collections import deque


class CellState(Enum):
    HIDDEN = "HIDDEN"
    REVEALED = "REVEALED"
    FLAGGED = "FLAGGED"


class GameState(Enum):
    PLAYING = "PLAYING"
    GAME_OVER = "GAME_OVER"
    WIN = "WIN"


class Cell:
    def __init__(self):
        self.state = CellState.HIDDEN
        self.has_mine = False
        self.adjacent_mines = 0

    def __repr__(self):
        return f"Cell(state={self.state}, mine={self.has_mine}, adj={self.adjacent_mines})"


class Board:
    def __init__(self, rows: int, cols: int, mines: int, seed=None):
        if rows <= 0 or cols <= 0:
            raise ValueError("Board dimensions must be positive")
        if mines < 0 or mines >= rows * cols:
            raise ValueError("Invalid mine count")

        self.rows = rows
        self.cols = cols
        self.mines = mines
        self.game_state = GameState.PLAYING
        self._cells = [[Cell() for _ in range(cols)] for _ in range(rows)]
        self._mines_placed = False
        self._seed = seed

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def get_cell(self, row: int, col: int) -> Cell:
        self._validate_pos(row, col)
        return self._cells[row][col]

    def reveal(self, row: int, col: int):
        """Left-click: reveal a cell. Mines placed on first click."""
        if self.game_state != GameState.PLAYING:
            return

        self._validate_pos(row, col)
        cell = self._cells[row][col]

        if cell.state != CellState.HIDDEN:
            return

        if not self._mines_placed:
            self._place_mines(safe_row=row, safe_col=col)

        if cell.has_mine:
            cell.state = CellState.REVEALED
            self.game_state = GameState.GAME_OVER
            self._reveal_all_mines()
            return

        self._flood_fill(row, col)
        self._check_win()

    def toggle_flag(self, row: int, col: int):
        """Right-click: place or remove a flag on a hidden cell."""
        if self.game_state != GameState.PLAYING:
            return

        self._validate_pos(row, col)
        cell = self._cells[row][col]

        if cell.state == CellState.HIDDEN:
            cell.state = CellState.FLAGGED
        elif cell.state == CellState.FLAGGED:
            cell.state = CellState.HIDDEN

    def count_adjacent_mines(self, row: int, col: int) -> int:
        """Return number of mines in the 8 neighboring cells."""
        self._validate_pos(row, col)
        return self._cells[row][col].adjacent_mines

    def is_game_over(self) -> bool:
        return self.game_state == GameState.GAME_OVER

    def is_win(self) -> bool:
        return self.game_state == GameState.WIN

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _validate_pos(self, row: int, col: int):
        if not (0 <= row < self.rows and 0 <= col < self.cols):
            raise ValueError(f"Position ({row},{col}) out of bounds")

    def _place_mines(self, safe_row: int, safe_col: int):
        """Place mines randomly, avoiding the first-click cell."""
        rng = random.Random(self._seed)
        all_positions = [
            (r, c)
            for r in range(self.rows)
            for c in range(self.cols)
            if not (r == safe_row and c == safe_col)
        ]
        mine_positions = rng.sample(all_positions, self.mines)
        for r, c in mine_positions:
            self._cells[r][c].has_mine = True

        # Pre-compute adjacent mine counts
        for r in range(self.rows):
            for c in range(self.cols):
                if not self._cells[r][c].has_mine:
                    self._cells[r][c].adjacent_mines = self._count_neighbors(r, c)

        self._mines_placed = True

    def _count_neighbors(self, row: int, col: int) -> int:
        count = 0
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if dr == 0 and dc == 0:
                    continue
                nr, nc = row + dr, col + dc
                if 0 <= nr < self.rows and 0 <= nc < self.cols:
                    if self._cells[nr][nc].has_mine:
                        count += 1
        return count

    def _flood_fill(self, row: int, col: int):
        """BFS flood-fill: reveal connected cells with 0 adjacent mines."""
        queue = deque()
        queue.append((row, col))

        while queue:
            r, c = queue.popleft()
            cell = self._cells[r][c]

            if cell.state == CellState.REVEALED:
                continue
            if cell.state == CellState.FLAGGED:
                continue

            cell.state = CellState.REVEALED

            if cell.adjacent_mines == 0 and not cell.has_mine:
                for dr in (-1, 0, 1):
                    for dc in (-1, 0, 1):
                        if dr == 0 and dc == 0:
                            continue
                        nr, nc = r + dr, c + dc
                        if 0 <= nr < self.rows and 0 <= nc < self.cols:
                            if self._cells[nr][nc].state == CellState.HIDDEN:
                                queue.append((nr, nc))

    def _check_win(self):
        """Win when every non-mine cell is revealed."""
        for r in range(self.rows):
            for c in range(self.cols):
                cell = self._cells[r][c]
                if not cell.has_mine and cell.state != CellState.REVEALED:
                    return
        self.game_state = GameState.WIN

    def _reveal_all_mines(self):
        """On game-over, reveal all mine locations."""
        for r in range(self.rows):
            for c in range(self.cols):
                if self._cells[r][c].has_mine:
                    self._cells[r][c].state = CellState.REVEALED
