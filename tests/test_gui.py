"""Headless GUI tests (SDL dummy video driver), driven by synthetic mouse and key events."""

import os
import threading
import time
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

try:
    import pygame
except ImportError:  # pragma: no cover
    pygame = None

if pygame is not None:
    from chess_game.ai import Level
    from chess_game.board import BLACK, WHITE, square
    from chess_game.gui.app import App, PLAYING, SETUP
    from chess_game.gui.render import PieceSprites


@unittest.skipIf(pygame is None, "pygame not installed")
class GuiTests(unittest.TestCase):
    def make_app(self, fen=None, player=WHITE, level=Level.EASY, start=True):
        app = App(fen)
        app.player, app.level = player, level
        app.draw()
        if start:
            app.start_game()
            app.draw()
        self.addCleanup(app.quit)
        return app

    def click(self, app, pos):
        app.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos))
        app.update()
        app.draw()

    def click_sq(self, app, name):
        self.click(app, app.view.square_rect(square(name)).center)

    def key(self, app, key):
        app.handle_event(pygame.event.Event(pygame.KEYDOWN, key=key))
        app.update()
        app.draw()

    def wait_ai(self, app, timeout=15.0):
        deadline = time.monotonic() + timeout
        while app.ai_thinking and time.monotonic() < deadline:
            app.update()
            app.draw()
            time.sleep(0.01)
        self.assertFalse(app.ai_thinking, "AI did not answer in time")

    # ------------------------------------------------------------------ tests
    def test_setup_screen_choices(self):
        app = self.make_app(start=False)
        self.assertEqual(app.state, SETUP)
        black_button = next(b for b in app.setup_buttons if b.label == "Black")
        hard_button = next(b for b in app.setup_buttons if b.label == "Hard")
        start_button = next(b for b in app.setup_buttons if b.label == "Start game")
        self.click(app, black_button.rect.center)
        self.click(app, hard_button.rect.center)
        self.assertEqual((app.player, app.level), (BLACK, Level.HARD))
        app.level = Level.EASY  # keep the test fast
        self.click(app, start_button.rect.center)
        self.assertEqual(app.state, PLAYING)

    def test_black_is_flipped_and_ai_moves_first(self):
        app = self.make_app(player=BLACK)
        self.assertTrue(app.view.flipped)
        # With Black at the bottom, a8's square is at the bottom right.
        self.assertEqual(app.view.square_at(app.view.square_rect(square("a8")).center), square("a8"))
        self.assertGreater(app.view.square_rect(square("a8")).x, app.view.square_rect(square("h8")).x)
        self.wait_ai(app)
        self.assertEqual(len(app.game.moves), 1)
        self.assertEqual(app.game.turn, BLACK)

    def test_white_at_bottom(self):
        app = self.make_app()
        self.assertFalse(app.view.flipped)
        self.assertGreater(app.view.square_rect(square("e2")).y, app.view.square_rect(square("e7")).y)
        self.assertEqual(sum(p is not None for p in app.game.board.squares), 32)

    def test_select_and_move(self):
        app = self.make_app()
        self.click_sq(app, "e2")
        self.assertEqual(app.selected, square("e2"))
        self.click_sq(app, "e4")
        self.assertEqual(app.game.moves[0].uci(), "e2e4")
        # The Easy AI may already have replied; waiting covers both cases.
        self.wait_ai(app)
        self.assertEqual(len(app.game.moves), 2)

    def test_illegal_destination_and_reselection(self):
        app = self.make_app()
        self.click_sq(app, "e2")
        self.click_sq(app, "e5")  # not a legal destination, empty: clears selection
        self.assertEqual(app.game.moves, [])
        self.assertIsNone(app.selected)
        self.click_sq(app, "e2")
        self.click_sq(app, "g1")  # own piece: becomes selected
        self.assertEqual(app.game.moves, [])
        self.assertEqual(app.selected, square("g1"))
        self.click_sq(app, "e7")  # enemy piece, not a target: clears selection
        self.assertIsNone(app.selected)

    def test_input_blocked_while_ai_thinks(self):
        app = self.make_app(level=Level.HARD)
        self.click_sq(app, "e2")
        self.click_sq(app, "e4")
        self.assertTrue(app.ai_thinking)
        self.click_sq(app, "d2")
        self.assertIsNone(app.selected)
        self.assertEqual(len(app.game.moves), 1)

    def test_promotion_dialog(self):
        app = self.make_app("4k3/P7/8/8/8/8/8/4K3 w - - 0 1")
        self.click_sq(app, "a7")
        self.click_sq(app, "a8")
        self.assertIsNotNone(app.promotion)
        self.assertEqual(app.game.moves, [])
        dialog = app.promotion[0]
        rook_cell = dialog.cells[dialog.CHOICES.index("r")]
        self.click(app, rook_cell.center)
        self.assertIsNone(app.promotion)
        self.assertEqual(app.game.board.piece_at(square("a8")), "R")

    def test_check_highlight_square(self):
        # The player (White) is in check from the rook on a1; no AI involved.
        app = self.make_app("4k3/8/8/8/8/8/8/r3K3 w - - 0 1")
        self.assertEqual(app.check_square(), square("e1"))
        self.assertEqual(app._status(), "Check! Your move")
        # The red glow tints the king's square: its edge midpoint is redder than a plain square's.
        r = app.view.square_rect(square("e1"))
        plain = app.view.square_rect(square("g1"))
        tinted = app.screen.get_at((r.centerx, r.bottom - 3))
        normal = app.screen.get_at((plain.centerx, plain.bottom - 3))
        self.assertGreater(tinted.r - tinted.g, normal.r - normal.g)
        self.click_sq(app, "e1")
        self.click_sq(app, "e2")
        self.assertIsNone(app.check_square())

    def test_game_over_display_and_input_stops(self):
        # After 1. f3 e5 2. g4, the AI (Black) mates with Qh4.
        app = self.make_app("rnbqkbnr/pppp1ppp/8/4p3/6P1/5P2/PPPPP2P/RNBQKBNR b KQkq - 0 2", level=Level.MEDIUM)
        self.wait_ai(app)
        result = app.game.result()
        self.assertIsNotNone(result)
        self.assertEqual(result.describe(), "Checkmate — Black wins")
        self.assertEqual(app._status(), "Game over")
        moves = len(app.game.moves)
        self.click_sq(app, "a2")
        self.click_sq(app, "a3")
        self.assertEqual(len(app.game.moves), moves)

    def test_undo_full_turn(self):
        app = self.make_app()
        self.click_sq(app, "e2")
        self.click_sq(app, "e4")
        self.wait_ai(app)
        self.key(app, pygame.K_u)
        self.assertEqual(app.game.moves, [])
        self.assertEqual(app.game.turn, WHITE)
        self.assertFalse(app.ai_thinking)

    def test_undo_while_ai_thinking(self):
        app = self.make_app(level=Level.HARD)
        self.click_sq(app, "e2")
        self.click_sq(app, "e4")
        self.assertTrue(app.ai_thinking)
        undo_button = app.panel_buttons[0]
        self.click(app, undo_button.rect.center)
        self.assertEqual(app.game.moves, [])
        self.assertFalse(app.ai_thinking)
        time.sleep(0.2)
        app.update()
        self.assertEqual(app.game.moves, [])  # stale AI result ignored

    def test_undo_as_black_keeps_ai_first_move(self):
        app = self.make_app(player=BLACK)
        self.wait_ai(app)
        self.assertFalse(app._can_undo())  # nothing of the player's to take back
        reply = next(m for m in app.game.legal_moves())
        self.click_sq(app, "abcdefgh"[reply.frm & 7] + str((reply.frm >> 3) + 1))
        self.click_sq(app, "abcdefgh"[reply.to & 7] + str((reply.to >> 3) + 1))
        self.wait_ai(app)
        self.key(app, pygame.K_u)
        self.assertEqual(len(app.game.moves), 1)
        self.assertEqual(app.game.turn, BLACK)

    def test_new_game_returns_to_setup(self):
        app = self.make_app()
        self.click_sq(app, "e2")
        self.click_sq(app, "e4")
        new_button = app.panel_buttons[1]
        self.click(app, new_button.rect.center)
        self.assertEqual(app.state, SETUP)
        self.assertFalse(app.ai_thinking)

    def test_window_responsive_and_close_during_search(self):
        app = self.make_app("r1bq1rk1/pp2bppp/2n1pn2/3p4/2PP4/2N1PN2/PP1B1PPP/R2QKB1R b - - 0 8", level=Level.HARD)
        self.assertTrue(app.ai_thinking)
        # Frames keep coming while the AI searches.
        start = time.monotonic()
        frames = 0
        while time.monotonic() - start < 0.5:
            app.step()
            frames += 1
        self.assertGreater(frames, 5)
        workers = [t for t in threading.enumerate() if t.name == "chess-ai"]
        app.handle_event(pygame.event.Event(pygame.QUIT))
        self.assertFalse(app.running)
        for t in workers:
            t.join(timeout=1.0)
            self.assertFalse(t.is_alive(), "AI thread did not stop promptly")

    def test_piece_sprites_load_png_assets(self):
        app = self.make_app()
        sprites = app.view.pieces
        self.assertTrue(sprites.uses_assets)
        expected = {"K", "Q", "R", "B", "N", "P", "k", "q", "r", "b", "n", "p"}
        self.assertEqual(set(sprites.images.keys()), expected)
        for surf in sprites.images.values():
            self.assertEqual(surf.get_size(), (sprites.size, sprites.size))
        # Scaling to a different square size preserves all 12 assets at the new size.
        scaled = PieceSprites(64)
        self.assertTrue(scaled.uses_assets)
        for surf in scaled.images.values():
            self.assertEqual(surf.get_size(), (64, 64))

    def test_piece_sprites_fallback_without_assets(self):
        app = self.make_app()
        fallback = PieceSprites(80, use_glyphs=False, assets_dir=None)
        self.assertFalse(fallback.uses_assets)
        self.assertFalse(fallback.uses_glyphs)
        self.assertEqual(len(fallback.images), 12)


if __name__ == "__main__":
    unittest.main()
