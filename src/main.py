"""
main.py — Interfaz gráfica del Buscaminas con pygame-ce.
Separada completamente de la lógica del juego (src/models.py).

Controles:
  - Clic izquierdo : revelar casilla
  - Clic derecho   : colocar/quitar bandera
  - R              : reiniciar partida
  - ESC            : salir
"""

import sys
import os
import time

try:
    import pygame
except ImportError:
    print("pygame-ce no instalado. Ejecuta: pip install pygame-ce")
    sys.exit(1)

sys.path.insert(0, os.path.dirname(__file__))
from models import Board, CellState, GameState

# ── Configuración ──────────────────────────────────────────────────────
ROWS        = 9
COLS        = 9
MINES       = 10
CELL_SIZE   = 48
HEADER_H    = 60
WIN_W       = COLS * CELL_SIZE
WIN_H       = ROWS * CELL_SIZE + HEADER_H

# Paleta
C_BG        = (30,  30,  30)
C_HIDDEN    = (80,  80,  80)
C_REVEALED  = (200, 200, 200)
C_MINE_BG   = (200,  50,  50)
C_FLAG_BG   = (255, 165,   0)
C_GRID      = (50,  50,  50)
C_HEADER    = (20,  20,  20)
C_WIN       = (50, 200,  50)
C_LOSE      = (200,  50,  50)
C_WHITE     = (255, 255, 255)
C_BLACK     = (0,   0,   0)

# Colores por número de minas adyacentes (clásico)
NUM_COLORS = {
    1: (  0,   0, 255),
    2: (  0, 128,   0),
    3: (255,   0,   0),
    4: (  0,   0, 128),
    5: (128,   0,   0),
    6: (  0, 128, 128),
    7: (  0,   0,   0),
    8: (128, 128, 128),
}


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIN_W, WIN_H))
    pygame.display.set_caption("Buscaminas — TDD")
    clock  = pygame.time.Clock()

    font_num   = pygame.font.SysFont("Arial", 22, bold=True)
    font_hdr   = pygame.font.SysFont("Arial", 24, bold=True)
    font_emoji = pygame.font.SysFont("Segoe UI Emoji", 20)

    board      = Board(ROWS, COLS, MINES)
    start_time = None
    elapsed    = 0

    def new_game():
        nonlocal board, start_time, elapsed
        board      = Board(ROWS, COLS, MINES)
        start_time = None
        elapsed    = 0

    running = True
    while running:
        # ── Eventos ──────────────────────────────────────────────────
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_r:
                    new_game()

            elif event.type == pygame.MOUSEBUTTONDOWN:
                mx, my = event.pos
                if my < HEADER_H:
                    # Clic en cabecera → reiniciar
                    new_game()
                    continue

                col = mx // CELL_SIZE
                row = (my - HEADER_H) // CELL_SIZE

                if board.game_state == GameState.PLAYING:
                    if event.button == 1:        # izquierdo
                        if start_time is None:
                            start_time = time.time()
                        board.reveal(row, col)
                    elif event.button == 3:      # derecho
                        board.toggle_flag(row, col)

        # ── Temporizador ─────────────────────────────────────────────
        if board.game_state == GameState.PLAYING and start_time is not None:
            elapsed = int(time.time() - start_time)

        # ── Dibujo ───────────────────────────────────────────────────
        screen.fill(C_BG)
        _draw_header(screen, board, elapsed, font_hdr, font_emoji)
        _draw_board(screen, board, font_num, font_emoji)

        pygame.display.flip()
        clock.tick(30)

    pygame.quit()


def _draw_header(screen, board, elapsed, font, font_emoji):
    pygame.draw.rect(screen, C_HEADER, (0, 0, WIN_W, HEADER_H))

    # Estado del juego
    if board.game_state == GameState.WIN:
        msg     = "  VICTORIA  "
        color   = C_WIN
    elif board.game_state == GameState.GAME_OVER:
        msg     = "  GAME OVER  "
        color   = C_LOSE
    else:
        msg     = "  JUGANDO  "
        color   = C_WHITE

    surf = font.render(msg, True, color)
    screen.blit(surf, (WIN_W // 2 - surf.get_width() // 2, HEADER_H // 2 - surf.get_height() // 2))

    # Minas restantes (flags colocadas)
    flags = sum(
        board.get_cell(r, c).state == CellState.FLAGGED
        for r in range(board.rows)
        for c in range(board.cols)
    )
    mines_left = board.mines - flags
    left_surf  = font.render(f"Minas: {mines_left}", True, C_WHITE)
    screen.blit(left_surf, (8, HEADER_H // 2 - left_surf.get_height() // 2))

    # Temporizador
    t_surf = font.render(f"{elapsed:03d}s", True, C_WHITE)
    screen.blit(t_surf, (WIN_W - t_surf.get_width() - 8, HEADER_H // 2 - t_surf.get_height() // 2))


def _draw_board(screen, board, font_num, font_emoji):
    for r in range(board.rows):
        for c in range(board.cols):
            x = c * CELL_SIZE
            y = r * CELL_SIZE + HEADER_H
            rect = pygame.Rect(x, y, CELL_SIZE, CELL_SIZE)

            cell = board.get_cell(r, c)

            if cell.state == CellState.HIDDEN:
                pygame.draw.rect(screen, C_HIDDEN, rect)

            elif cell.state == CellState.FLAGGED:
                pygame.draw.rect(screen, C_FLAG_BG, rect)
                flag = font_emoji.render("🚩", True, C_BLACK)
                screen.blit(flag, flag.get_rect(center=rect.center))

            elif cell.state == CellState.REVEALED:
                if cell.has_mine:
                    pygame.draw.rect(screen, C_MINE_BG, rect)
                    mine = font_emoji.render("💣", True, C_BLACK)
                    screen.blit(mine, mine.get_rect(center=rect.center))
                else:
                    pygame.draw.rect(screen, C_REVEALED, rect)
                    if cell.adjacent_mines > 0:
                        color = NUM_COLORS.get(cell.adjacent_mines, C_BLACK)
                        num   = font_num.render(str(cell.adjacent_mines), True, color)
                        screen.blit(num, num.get_rect(center=rect.center))

            # Borde de la cuadrícula
            pygame.draw.rect(screen, C_GRID, rect, 1)


if __name__ == "__main__":
    main()
