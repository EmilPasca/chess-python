"""Pygame application: setup screen, play against the AI, game over."""

from __future__ import annotations

import os
import queue
import threading
from typing import Optional

import pygame

from ..ai import Level, choose_move
from ..board import BLACK, WHITE, Move, color_of, square_name
from ..game import Game
from .render import BoardView
from .widgets import BG, MUTED, PANEL, TEXT, Button, PromotionDialog

SQUARE = 80
BOARD_PX = 8 * SQUARE
PANEL_W = 240
WIDTH, HEIGHT = BOARD_PX + PANEL_W, BOARD_PX
FPS = 30

SETUP, PLAYING = "setup", "playing"


class App:
    def __init__(self, start_fen: Optional[str] = None) -> None:
        pygame.init()
        pygame.display.set_caption("Chess")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 30)
        self.small = pygame.font.Font(None, 24)
        self.big = pygame.font.Font(None, 56)
        self.view = BoardView((0, 0), SQUARE)
        self.start_fen = start_fen  # for testing positions; None = standard start

        self.state = SETUP
        self.player = WHITE
        self.level = Level.MEDIUM
        self.game = Game()
        self.start_fullmove = 1
        self.selected: Optional[int] = None
        self.promotion: Optional[tuple[PromotionDialog, list[Move]]] = None
        self.running = True

        # AI worker state.
        self._ai_results: queue.Queue = queue.Queue()
        self._ai_stop = threading.Event()
        self._ai_generation = 0
        self.ai_thinking = False

        self._build_buttons()

    # ---------------------------------------------------------------- setup
    def _build_buttons(self) -> None:
        cx = WIDTH // 2
        def setter(attr, value):
            return lambda: setattr(self, attr, value)

        self.setup_buttons = [
            Button(pygame.Rect(cx - 170, 230, 160, 50), "White", setter("player", WHITE), lambda: self.player == WHITE),
            Button(pygame.Rect(cx + 10, 230, 160, 50), "Black", setter("player", BLACK), lambda: self.player == BLACK),
        ]
        for i, level in enumerate(Level):
            self.setup_buttons.append(
                Button(
                    pygame.Rect(cx - 255 + i * 175, 360, 160, 50),
                    level.value.capitalize(),
                    setter("level", level),
                    lambda lv=level: self.level == lv,
                )
            )
        self.setup_buttons.append(Button(pygame.Rect(cx - 110, 470, 220, 60), "Start game", self.start_game))

        px = BOARD_PX + 20
        self.panel_buttons = [
            Button(pygame.Rect(px, HEIGHT - 140, PANEL_W - 40, 50), "Undo (U)", self.undo, enabled=self._can_undo),
            Button(pygame.Rect(px, HEIGHT - 75, PANEL_W - 40, 50), "New game (N)", self.new_game),
        ]

    def start_game(self) -> None:
        self._cancel_ai()
        self.game = Game(self.start_fen) if self.start_fen else Game()
        self.start_fullmove = self.game.board.fullmove
        self.view.flipped = self.player == BLACK
        self.selected = None
        self.promotion = None
        self.state = PLAYING
        self._maybe_start_ai()

    def new_game(self) -> None:
        self._cancel_ai()
        self.selected = None
        self.promotion = None
        self.state = SETUP

    # ------------------------------------------------------------------- AI
    def _ai_to_move(self) -> bool:
        return self.state == PLAYING and self.game.turn != self.player and not self.game.is_over()

    def _maybe_start_ai(self) -> None:
        if not self._ai_to_move() or self.ai_thinking:
            return
        self._ai_generation += 1
        self._ai_stop = threading.Event()
        self.ai_thinking = True
        snapshot = self.game.copy()
        generation, stop, level = self._ai_generation, self._ai_stop, self.level

        def work() -> None:
            move = choose_move(snapshot, level, stop=stop)
            self._ai_results.put((generation, move))

        threading.Thread(target=work, name="chess-ai", daemon=True).start()

    def _cancel_ai(self) -> None:
        self._ai_stop.set()
        self._ai_generation += 1  # any result still in flight is now stale
        self.ai_thinking = False

    def _poll_ai(self) -> None:
        try:
            while True:
                generation, move = self._ai_results.get_nowait()
                if generation != self._ai_generation or not self.ai_thinking:
                    continue
                self.ai_thinking = False
                if move is not None and self._ai_to_move():
                    self.game.push(move)
        except queue.Empty:
            pass

    # ---------------------------------------------------------------- input
    def _can_undo(self) -> bool:
        return self.state == PLAYING and any(
            self._mover_of(i) == self.player for i in range(len(self.game.moves))
        )

    def _mover_of(self, index: int) -> str:
        """Colour that played game.moves[index]."""
        plies_after = len(self.game.moves) - index
        if plies_after % 2 == 0:
            return self.game.turn
        return BLACK if self.game.turn == WHITE else WHITE

    def undo(self) -> None:
        """Take back the player's last move and the AI's reply to it."""
        if not self._can_undo():
            return
        self._cancel_ai()
        self.selected = None
        self.promotion = None
        while self.game.moves:
            self.game.undo()
            if self.game.turn == self.player:
                break
        self._maybe_start_ai()

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.QUIT:
            self.quit()
            return
        if self.state == SETUP:
            for b in self.setup_buttons:
                if b.handle(event):
                    return
            return
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_u:
                self.undo()
            elif event.key == pygame.K_n:
                self.new_game()
            elif event.key == pygame.K_ESCAPE:
                self.selected = None
            return
        for b in self.panel_buttons:
            if b.handle(event):
                return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self._click(event.pos)

    def _click(self, pos: tuple[int, int]) -> None:
        if self.promotion is not None:
            dialog, options = self.promotion
            choice = dialog.choice_at(pos)
            if choice is not None:
                self.promotion = None
                self._play(next(m for m in options if m.promotion == choice))
            return
        if self.game.is_over() or self.ai_thinking or self.game.turn != self.player:
            return
        sq = self.view.square_at(pos)
        if sq is None:
            return
        piece = self.game.board.piece_at(sq)
        if self.selected is not None:
            moves = [m for m in self.game.legal_moves_from(self.selected) if m.to == sq]
            if moves:
                if moves[0].promotion:
                    white = self.player == WHITE
                    dialog = PromotionDialog(self.view.rect.center, SQUARE, white, self.view.pieces)
                    self.promotion = (dialog, moves)
                else:
                    self._play(moves[0])
                return
        if piece is not None and color_of(piece) == self.player and sq != self.selected:
            self.selected = sq
        else:
            self.selected = None

    def _play(self, move: Move) -> None:
        self.selected = None
        self.game.push(move)
        self._maybe_start_ai()

    def quit(self) -> None:
        self._cancel_ai()
        self.running = False

    # --------------------------------------------------------------- frames
    def update(self) -> None:
        self._poll_ai()
        self._maybe_start_ai()

    def draw(self) -> None:
        self.screen.fill(BG)
        if self.state == SETUP:
            self._draw_setup()
        else:
            self._draw_playing()
        pygame.display.flip()

    def _text(self, text: str, font, color, **pos) -> None:
        img = font.render(text, True, color)
        self.screen.blit(img, img.get_rect(**pos))

    def _draw_setup(self) -> None:
        cx = WIDTH // 2
        self._text("Chess", self.big, TEXT, center=(cx, 110))
        self._text("Play as", self.font, MUTED, center=(cx, 200))
        self._text("Computer difficulty", self.font, MUTED, center=(cx, 330))
        for b in self.setup_buttons:
            b.draw(self.screen, self.font)

    def _draw_playing(self) -> None:
        g = self.game
        targets = [m.to for m in g.legal_moves_from(self.selected)] if self.selected is not None else []
        check_sq = self.check_square()
        self.view.draw(self.screen, g.board.squares, self.selected, targets, g.last_move, check_sq)
        self._draw_panel()
        result = g.result()
        if result is not None:
            self._draw_banner(result.describe(), "Press New game to play again")
        if self.promotion is not None:
            self.promotion[0].draw(self.screen, self.font)

    def check_square(self) -> Optional[int]:
        """Square of the king in check, if the side to move is in check."""
        g = self.game
        return g.board.king_sq[g.turn] if g.is_check() else None

    def _status(self) -> str:
        g = self.game
        result = g.result()
        if result is not None:
            return "Game over"
        if self.ai_thinking:
            return "Computer is thinking…"
        if g.turn == self.player:
            return "Check! Your move" if g.is_check() else "Your move"
        return "Computer to move"

    def _draw_panel(self) -> None:
        x = BOARD_PX
        pygame.draw.rect(self.screen, PANEL, (x, 0, PANEL_W, HEIGHT))
        you = "White" if self.player == WHITE else "Black"
        self._text(f"You: {you}", self.font, TEXT, topleft=(x + 20, 20))
        self._text(f"Level: {self.level.value.capitalize()}", self.small, MUTED, topleft=(x + 20, 52))
        self._text(self._status(), self.font, TEXT, topleft=(x + 20, 95))
        # Recent moves, one numbered line per full move.
        y = 140
        for line in self._move_lines()[-14:]:
            self._text(line, self.small, MUTED, topleft=(x + 20, y))
            y += 22
        for b in self.panel_buttons:
            b.draw(self.screen, self.font)

    def _first_mover(self) -> str:
        return self._mover_of(0) if self.game.moves else self.game.turn

    def _move_lines(self) -> list[str]:
        lines = []
        moves = self.game.moves
        number = self.start_fullmove
        i = 0
        if moves and self._first_mover() == BLACK:
            lines.append(f"{number}. …  {self._fmt(moves[0])}")
            number += 1
            i = 1
        while i < len(moves):
            pair = moves[i:i + 2]
            lines.append(f"{number}. " + "  ".join(self._fmt(m) for m in pair))
            number += 1
            i += 2
        return lines

    @staticmethod
    def _fmt(m: Move) -> str:
        return square_name(m.frm) + "-" + square_name(m.to) + (("=" + m.promotion.upper()) if m.promotion else "")

    def _draw_banner(self, title: str, subtitle: str) -> None:
        rect = pygame.Rect(0, 0, BOARD_PX - 80, 130)
        rect.center = self.view.rect.center
        shade = pygame.Surface(rect.size, pygame.SRCALPHA)
        shade.fill((20, 20, 24, 215))
        self.screen.blit(shade, rect)
        self._text(title, self.big, TEXT, center=(rect.centerx, rect.centery - 18))
        self._text(subtitle, self.small, MUTED, center=(rect.centerx, rect.centery + 32))

    # ------------------------------------------------------------------ run
    def step(self) -> None:
        for event in pygame.event.get():
            self.handle_event(event)
        self.update()
        if self.running:
            self.draw()

    def run(self) -> None:
        while self.running:
            self.step()
            self.clock.tick(FPS)
        pygame.quit()


def run() -> None:
    App(os.environ.get("CHESS_START_FEN") or None).run()
