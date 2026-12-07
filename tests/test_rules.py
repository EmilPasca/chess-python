"""Tests for the Game class: legality, undo, repetition and game endings."""

import unittest

from chess_game.board import BLACK, START_FEN, WHITE, square
from chess_game.game import Game, IllegalMoveError


def play(game, *ucis):
    for u in ucis:
        game.push(u)


class GameBasicsTests(unittest.TestCase):
    def test_new_game(self):
        g = Game()
        self.assertEqual(g.fen(), START_FEN)
        self.assertEqual(len(g.legal_moves()), 20)
        self.assertIsNone(g.result())

    def test_illegal_rejected_unchanged(self):
        g = Game()
        with self.assertRaises(IllegalMoveError):
            g.push("e2e5")
        self.assertEqual(g.fen(), START_FEN)
        self.assertEqual(g.moves, [])

    def test_promotion_requires_piece(self):
        g = Game("8/P3k3/8/8/8/8/8/4K3 w - - 0 1")
        with self.assertRaises(IllegalMoveError):
            g.push("a7a8")
        g.push("a7a8n")
        self.assertEqual(g.board.piece_at(square("a8")), "N")

    def test_check_reported(self):
        g = Game("4r1k1/8/8/8/8/8/8/4K3 w - - 0 1")
        self.assertTrue(g.is_check())

    def test_undo_restores_state(self):
        g = Game()
        play(g, "e2e4", "d7d5", "e4d5")
        fen = g.fen()
        play(g, "c7c5")
        g.undo()
        self.assertEqual(g.fen(), fen)
        self.assertEqual(g.undo().uci(), "e4d5")
        self.assertEqual(g.undo().uci(), "d7d5")
        self.assertEqual(g.undo().uci(), "e2e4")
        self.assertEqual(g.fen(), START_FEN)
        self.assertIsNone(g.undo())

    def test_undo_restores_repetition_counts(self):
        g = Game()
        before = dict(g.repetitions)
        play(g, "g1f3", "g8f6", "f3g1", "f6g8")
        self.assertEqual(max(g.repetitions.values()), 2)
        for _ in range(4):
            g.undo()
        self.assertEqual(dict(g.repetitions), before)

    def test_moves_after_game_over_rejected(self):
        g = Game()
        play(g, "f2f3", "e7e5", "g2g4", "d8h4")
        with self.assertRaises(IllegalMoveError):
            g.push("a2a3")


class GameEndTests(unittest.TestCase):
    def test_fools_mate(self):
        g = Game()
        play(g, "f2f3", "e7e5", "g2g4", "d8h4")
        r = g.result()
        self.assertEqual((r.score, r.reason, r.winner), ("0-1", "checkmate", BLACK))
        self.assertEqual(r.describe(), "Checkmate — Black wins")

    def test_stalemate(self):
        g = Game("7k/5Q2/6K1/8/8/8/8/8 b - - 0 1")
        r = g.result()
        self.assertEqual((r.score, r.reason, r.winner), ("1/2-1/2", "stalemate", None))
        self.assertEqual(r.describe(), "Draw by stalemate")

    def test_fifty_move_rule(self):
        g = Game("4k3/8/8/8/8/8/R7/4K3 w - - 99 80")
        self.assertIsNone(g.result())
        g.push("a2a3")
        self.assertEqual(g.result().reason, "fifty-move rule")

    def test_fifty_move_reset_by_pawn_move(self):
        g = Game("4k3/8/8/8/8/8/P7/R3K3 w - - 99 80")
        g.push("a2a3")
        self.assertIsNone(g.result())

    def test_checkmate_beats_fifty_move_rule(self):
        g = Game("6k1/5ppp/8/8/8/8/8/R5K1 w - - 99 80")
        g.push("a1a8")
        self.assertEqual(g.result().reason, "checkmate")

    def test_threefold_repetition(self):
        g = Game()
        play(g, "g1f3", "g8f6", "f3g1", "f6g8")
        self.assertIsNone(g.result())
        play(g, "g1f3", "g8f6", "f3g1", "f6g8")
        self.assertEqual(g.result().reason, "threefold repetition")

    def test_repetition_needs_same_castling_rights(self):
        g = Game("r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1")
        # The first king trip loses castling rights, so the starting placement
        # occurs three times at ply 8 but only twice without rights: no draw.
        play(g, "e1f1", "e8f8", "f1e1", "f8e8", "e1f1", "e8f8", "f1e1", "f8e8")
        self.assertIsNone(g.result())
        # Kings on f1/f8 without rights: plies 2, 6 and 10.
        play(g, "e1f1", "e8f8")
        self.assertEqual(g.result().reason, "threefold repetition")

    def test_insufficient_material(self):
        for fen in (
            "4k3/8/8/8/8/8/8/4K3 w - - 0 1",  # K v K
            "4k3/8/8/8/8/8/8/2B1K3 w - - 0 1",  # K+B v K
            "4k3/8/8/8/8/8/8/1N2K3 w - - 0 1",  # K+N v K
            "2b1k3/8/8/8/8/8/8/3BK3 w - - 0 1",  # K+B v K+B, both bishops on light squares
        ):
            with self.subTest(fen=fen):
                self.assertEqual(Game(fen).result().reason, "insufficient material")

    def test_sufficient_material(self):
        for fen in (
            "4k3/8/8/8/8/8/8/2B1KB2 w - - 0 1",  # two bishops, both colours
            "3bk3/8/8/8/8/8/8/3BK3 w - - 0 1",  # bishops on opposite colours
            "4k3/8/8/8/8/8/P7/4K3 w - - 0 1",  # a pawn
            "4k3/8/8/8/8/8/8/1NN1K3 w - - 0 1",  # two knights
        ):
            with self.subTest(fen=fen):
                self.assertIsNone(Game(fen).result())

    def test_side_to_move(self):
        g = Game()
        self.assertEqual(g.turn, WHITE)
        g.push("e2e4")
        self.assertEqual(g.turn, BLACK)


if __name__ == "__main__":
    unittest.main()
