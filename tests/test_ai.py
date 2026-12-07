import random
import sys
import threading
import time
import unittest

from chess_game.ai import LEVELS, Level, choose_move, evaluate
from chess_game.board import START_FEN, Board
from chess_game.game import Game

MIDDLEGAME = "r1bq1rk1/pp2bppp/2n1pn2/3p4/2PP4/2N1PN2/PP1B1PPP/R2QKB1R w KQ - 0 8"
ITALIAN = "r1bqk2r/pppp1ppp/2n2n2/2b1p3/2B1P3/3P1N2/PPP2PPP/RNBQK2R w KQkq - 4 5"


class EvaluationTests(unittest.TestCase):
    def test_start_is_balanced(self):
        self.assertEqual(evaluate(Board(START_FEN)), 0)

    def test_extra_queen(self):
        # Black's queen removed from the start position.
        score = evaluate(Board("rnb1kbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"))
        self.assertAlmostEqual(score, 900, delta=50)

    def test_mirror_symmetry(self):
        self.assertEqual(evaluate(Board(ITALIAN)), -evaluate(Board(
            "rnbqk2r/ppp2ppp/3p1n2/2b1p3/2B1P3/2N2N2/PPPP1PPP/R1BQK2R b KQkq - 4 5")))


class LevelTests(unittest.TestCase):
    def test_depth_increases(self):
        self.assertLessEqual(LEVELS[Level.EASY].depth, LEVELS[Level.MEDIUM].depth)
        self.assertLess(LEVELS[Level.MEDIUM].depth, LEVELS[Level.HARD].depth)
        self.assertLess(LEVELS[Level.EASY].depth, LEVELS[Level.HARD].depth)


class AiMoveTests(unittest.TestCase):
    def test_moves_are_legal(self):
        rng = random.Random(1)
        for level in Level:
            for fen in (START_FEN, ITALIAN, "8/P3k3/8/8/8/8/8/4K3 w - - 0 1"):
                g = Game(fen)
                with self.subTest(level=level, fen=fen):
                    m = choose_move(g, Level.EASY if level == Level.HARD else level, rng=rng)
                    self.assertIn(m, g.legal_moves())

    def test_short_self_play_is_legal(self):
        g = Game()
        rng = random.Random(7)
        for _ in range(16):
            if g.is_over():
                break
            m = choose_move(g, Level.EASY, rng=rng)
            self.assertIn(m, g.legal_moves())
            g.push(m)

    def test_none_when_game_over(self):
        mated = Game()
        for u in ("f2f3", "e7e5", "g2g4", "d8h4"):
            mated.push(u)
        self.assertIsNone(choose_move(mated, Level.MEDIUM))
        self.assertIsNone(choose_move(Game("7k/5Q2/6K1/8/8/8/8/8 b - - 0 1"), Level.MEDIUM))

    def test_mate_in_one_white(self):
        g = Game("6k1/5ppp/8/8/8/8/5PPP/R5K1 w - - 0 1")
        self.assertEqual(choose_move(g, Level.MEDIUM).uci(), "a1a8")

    def test_mate_in_one_black(self):
        g = Game("r5k1/5ppp/8/8/8/8/5PPP/6K1 b - - 0 1")
        self.assertEqual(choose_move(g, Level.MEDIUM).uci(), "a8a1")

    def test_takes_free_queen(self):
        g = Game("4k3/pp6/8/3q4/8/8/PP6/3RK3 w - - 0 1")
        self.assertEqual(choose_move(g, Level.MEDIUM).uci(), "d1d5")

    def test_promotes_to_queen(self):
        g = Game("8/P3k3/8/8/8/8/8/4K3 w - - 0 1")
        self.assertEqual(choose_move(g, Level.MEDIUM).uci(), "a7a8q")

    def test_no_queen_blunder_regression(self):
        # Hard once played Qxd7+?? here: windowed root bounds tied with the real
        # best score and the capture tie-break picked the losing capture.
        fen = "r1bqk2r/p1pp1ppp/2p2n2/8/1b2P3/2N5/PPP2PPP/R1BQKB1R w KQkq - 0 7"
        for level in (Level.MEDIUM, Level.HARD):
            with self.subTest(level=level):
                self.assertNotEqual(choose_move(Game(fen), level).uci(), "d1d7")

    def test_windowed_root_picks_a_truly_best_move(self):
        from chess_game.ai import _Searcher, _order_key, _ordered

        for fen in (ITALIAN, MIDDLEGAME, "r1bqk2r/p1pp1ppp/2p2n2/8/1b2P3/2N5/PPP2PPP/R1BQKB1R w KQkq - 0 7"):
            g = Game(fen)
            moves = _ordered(g.board, g.legal_moves())
            for depth in (2, 3):
                with self.subTest(fen=fen, depth=depth):
                    exact = dict(_Searcher(g.board.copy(), time.monotonic() + 999, None).root(g, moves, depth, True))
                    windowed = _Searcher(g.board.copy(), time.monotonic() + 999, None).root(g, moves, depth, False)
                    top = max(s for _, s in windowed)
                    self.assertEqual(top, max(exact.values()))
                    for m, s in windowed:
                        if s == top:  # every reported tie is a genuinely best move
                            self.assertEqual(exact[m], top, m.uci())

    def test_medium_within_time(self):
        start = time.monotonic()
        m = choose_move(Game(MIDDLEGAME), Level.MEDIUM)
        elapsed = time.monotonic() - start
        self.assertIsNotNone(m)
        self.assertLess(elapsed, 5.0)
        print(f"\n  medium middlegame move {m.uci()} in {elapsed:.2f}s", file=sys.stderr)

    def test_stop_event_aborts(self):
        stop = threading.Event()
        stop.set()
        start = time.monotonic()
        self.assertIsNone(choose_move(Game(MIDDLEGAME), Level.HARD, stop=stop))
        self.assertLess(time.monotonic() - start, 1.0)


if __name__ == "__main__":
    unittest.main()
