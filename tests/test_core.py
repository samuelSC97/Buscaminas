"""
test_core.py — Pruebas unitarias del Buscaminas escritas con TDD.

Ciclo seguido:
  RED   → Se escribe la prueba. Falla porque la clase/método no existe.
  GREEN → Se escribe el código mínimo para que pase.
  REFACTOR → Se limpia el código manteniendo todas las pruebas en verde.
"""

import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from models import Board, Cell, CellState, GameState


# ======================================================================
# Helpers
# ======================================================================

def make_board_with_mine(mine_row, mine_col, rows=3, cols=3):
    """
    Crea un tablero con UNA mina en posición conocida usando seed fija.
    El tablero coloca minas en el primer reveal, así que primero
    revelamos un lugar seguro para activar la lógica, luego comprobamos.
    """
    board = Board(rows, cols, mines=1, seed=42)
    return board


def board_preset(rows, cols, mine_positions):
    """
    Tablero con minas en posiciones fijas (sin aleatoriedad).
    Las minas se inyectan directamente para pruebas deterministas.
    """
    board = Board(rows, cols, mines=len(mine_positions), seed=0)
    # Forzar colocación manual de minas
    for r, c in mine_positions:
        board._cells[r][c].has_mine = True
    board._mines_placed = True
    # Recalcular adyacentes
    for r in range(rows):
        for c in range(cols):
            if not board._cells[r][c].has_mine:
                board._cells[r][c].adjacent_mines = board._count_neighbors(r, c)
    return board


# ======================================================================
# Sección 1 — Estructura básica del tablero
# ======================================================================

class TestBoardCreation:
    def test_board_has_correct_dimensions(self):
        board = Board(4, 5, mines=2)
        assert board.rows == 4
        assert board.cols == 5

    def test_all_cells_start_hidden(self):
        board = Board(3, 3, mines=1)
        for r in range(3):
            for c in range(3):
                assert board.get_cell(r, c).state == CellState.HIDDEN

    def test_no_mines_before_first_reveal(self):
        board = Board(3, 3, mines=2)
        mine_count = sum(
            board._cells[r][c].has_mine
            for r in range(3) for c in range(3)
        )
        assert mine_count == 0

    def test_invalid_dimensions_raise_error(self):
        with pytest.raises(ValueError):
            Board(0, 3, mines=1)

    def test_invalid_mine_count_raises_error(self):
        with pytest.raises(ValueError):
            Board(3, 3, mines=9)   # 9 == rows*cols, no queda celda segura


# ======================================================================
# Sección 2 — RF02: Revelar casilla segura
# ======================================================================

class TestRevealSafeCell:
    def test_reveal_safe_cell(self):
        """
        ATDD RF02: Al hacer clic en una casilla oculta sin mina,
        su estado cambia a REVEALED.
        """
        board = board_preset(3, 3, mine_positions=[(0, 0)])
        board.reveal(1, 1)
        assert board.get_cell(1, 1).state == CellState.REVEALED

    def test_reveal_safe_cell_does_not_change_game_state(self):
        board = board_preset(3, 3, mine_positions=[(0, 0)])
        board.reveal(1, 1)
        assert board.game_state == GameState.PLAYING

    def test_adjacent_mine_count_is_correct(self):
        """
        ATDD RF04: El valor numérico corresponde al número de minas
        en las 8 casillas adyacentes.
        """
        # Mina en (0,0) — la celda (1,1) tiene exactamente 1 mina adyacente
        board = board_preset(3, 3, mine_positions=[(0, 0)])
        board.reveal(1, 1)
        assert board.get_cell(1, 1).adjacent_mines == 1

    def test_revealed_cell_cannot_be_revealed_again(self):
        board = board_preset(3, 3, mine_positions=[(0, 0)])
        board.reveal(2, 2)
        board.reveal(2, 2)   # segunda vez — no debe lanzar error
        assert board.get_cell(2, 2).state == CellState.REVEALED


# ======================================================================
# Sección 3 — RF03: Flood fill (revelado en cadena)
# ======================================================================

class TestFloodFill:
    def test_flood_fill_reveals_connected_empty_cells(self):
        """
        ATDD RF03: Si la casilla revelada tiene 0 minas adyacentes,
        todas las casillas vacías conectadas se revelan automáticamente.
        """
        # Tablero 4x4 sin minas — todas las celdas tienen 0 adyacentes
        board = Board(4, 4, mines=0, seed=0)
        board._mines_placed = True   # no hay minas que colocar
        board.reveal(0, 0)
        for r in range(4):
            for c in range(4):
                assert board.get_cell(r, c).state == CellState.REVEALED

    def test_flood_fill_stops_at_numbered_cells(self):
        """
        El flood fill se detiene en celdas con minas adyacentes > 0.
        """
        # Mina en (0,0) — la celda (0,1) tendrá adjacent_mines=1
        board = board_preset(3, 3, mine_positions=[(0, 0)])
        board.reveal(2, 2)   # esquina lejana a la mina
        # Las celdas junto a la mina deben haberse revelado pero no la mina
        assert board.get_cell(0, 0).state != CellState.REVEALED
        assert board.get_cell(2, 2).state == CellState.REVEALED

    def test_flagged_cell_not_revealed_by_flood_fill(self):
        board = Board(4, 4, mines=0, seed=0)
        board._mines_placed = True
        board.toggle_flag(1, 1)
        board.reveal(0, 0)
        # La celda marcada con bandera no debe ser revelada por flood fill
        assert board.get_cell(1, 1).state == CellState.FLAGGED


# ======================================================================
# Sección 4 — RF05: Condición de derrota
# ======================================================================

class TestGameOver:
    def test_reveal_mine_triggers_game_over(self):
        """
        ATDD RF05: Al revelar una casilla con mina, el estado cambia a GAME_OVER.
        """
        board = board_preset(3, 3, mine_positions=[(2, 2)])
        board.reveal(2, 2)
        assert board.game_state == GameState.GAME_OVER

    def test_all_mines_revealed_on_game_over(self):
        """Tras GAME_OVER todas las minas quedan visibles."""
        board = board_preset(3, 3, mine_positions=[(0, 0), (1, 1)])
        board.reveal(0, 0)
        assert board.get_cell(0, 0).state == CellState.REVEALED
        assert board.get_cell(1, 1).state == CellState.REVEALED

    def test_controls_blocked_after_game_over(self):
        """Tras GAME_OVER los clicks adicionales no cambian el estado."""
        board = board_preset(3, 3, mine_positions=[(2, 2)])
        board.reveal(2, 2)
        board.reveal(0, 0)   # intento de acción posterior
        assert board.game_state == GameState.GAME_OVER
        assert board.get_cell(0, 0).state == CellState.HIDDEN

    def test_is_game_over_method(self):
        board = board_preset(3, 3, mine_positions=[(0, 0)])
        assert not board.is_game_over()
        board.reveal(0, 0)
        assert board.is_game_over()


# ======================================================================
# Sección 5 — RF06: Condición de victoria
# ======================================================================

class TestWinCondition:
    def test_all_safe_cells_revealed_triggers_win(self):
        """
        ATDD RF06: Cuando todas las casillas sin mina están reveladas,
        el estado cambia a WIN.
        """
        # Tablero 2x2 con 1 mina en (0,0)
        board = board_preset(2, 2, mine_positions=[(0, 0)])
        board.reveal(0, 1)
        board.reveal(1, 0)
        board.reveal(1, 1)
        assert board.game_state == GameState.WIN

    def test_win_does_not_require_flags_on_mines(self):
        board = board_preset(2, 2, mine_positions=[(0, 0)])
        board.reveal(0, 1)
        board.reveal(1, 0)
        board.reveal(1, 1)
        # Sin bandera en (0,0) igual debe ganar
        assert board.is_win()

    def test_is_win_method(self):
        board = board_preset(2, 2, mine_positions=[(0, 0)])
        assert not board.is_win()
        board.reveal(0, 1)
        board.reveal(1, 0)
        board.reveal(1, 1)
        assert board.is_win()


# ======================================================================
# Sección 6 — RF02 (Bandera): Toggle de bandera
# ======================================================================

class TestFlagToggle:
    def test_flag_toggle_on_hidden_cell(self):
        """
        ATDD RF02 (Bandera): El clic derecho en una casilla oculta
        coloca bandera; un segundo clic derecho la retira.
        """
        board = Board(3, 3, mines=1, seed=0)
        board.toggle_flag(0, 0)
        assert board.get_cell(0, 0).state == CellState.FLAGGED

        board.toggle_flag(0, 0)
        assert board.get_cell(0, 0).state == CellState.HIDDEN

    def test_cannot_flag_revealed_cell(self):
        board = board_preset(3, 3, mine_positions=[(2, 2)])
        board.reveal(0, 0)
        original_state = board.get_cell(0, 0).state
        board.toggle_flag(0, 0)
        assert board.get_cell(0, 0).state == original_state

    def test_cannot_reveal_flagged_cell(self):
        board = board_preset(3, 3, mine_positions=[(2, 2)])
        board.toggle_flag(1, 1)
        board.reveal(1, 1)
        assert board.get_cell(1, 1).state == CellState.FLAGGED

    def test_flag_blocked_after_game_over(self):
        board = board_preset(3, 3, mine_positions=[(0, 0)])
        board.reveal(0, 0)
        board.toggle_flag(1, 1)
        assert board.get_cell(1, 1).state == CellState.HIDDEN


# ======================================================================
# Sección 7 — RF04: Conteo de minas adyacentes
# ======================================================================

class TestAdjacentMineCount:
    def test_cell_surrounded_by_mines(self):
        """Celda central en tablero 3x3 con 8 minas alrededor."""
        board = Board(3, 3, mines=8, seed=0)
        board._mines_placed = True
        for r in range(3):
            for c in range(3):
                if not (r == 1 and c == 1):
                    board._cells[r][c].has_mine = True
        board._cells[1][1].adjacent_mines = board._count_neighbors(1, 1)
        assert board._cells[1][1].adjacent_mines == 8

    def test_corner_cell_max_neighbors_is_three(self):
        """Esquina (0,0) tiene máximo 3 vecinos."""
        board = board_preset(3, 3, mine_positions=[(0, 1), (1, 0), (1, 1)])
        assert board._cells[0][0].adjacent_mines == 3

    def test_cell_with_no_adjacent_mines(self):
        board = Board(3, 3, mines=0, seed=0)
        board._mines_placed = True
        for r in range(3):
            for c in range(3):
                board._cells[r][c].adjacent_mines = board._count_neighbors(r, c)
        assert board._cells[1][1].adjacent_mines == 0


# ======================================================================
# Sección 8 — Casos borde
# ======================================================================

class TestEdgeCases:
    def test_out_of_bounds_reveal_raises_error(self):
        board = Board(3, 3, mines=1)
        with pytest.raises(ValueError):
            board.reveal(5, 5)

    def test_out_of_bounds_flag_raises_error(self):
        board = Board(3, 3, mines=1)
        with pytest.raises(ValueError):
            board.toggle_flag(-1, 0)

    def test_mines_placed_after_first_reveal(self):
        board = Board(5, 5, mines=5, seed=7)
        assert not board._mines_placed
        board.reveal(2, 2)
        assert board._mines_placed

    def test_first_click_never_hits_mine(self):
        """La primera casilla revelada nunca puede ser una mina."""
        for seed in range(20):
            board = Board(3, 3, mines=8, seed=seed)
            board.reveal(1, 1)
            # Si el primer click fuera mina, game_state sería GAME_OVER
            assert board.game_state != GameState.GAME_OVER
