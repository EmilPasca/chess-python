"""Perft: count legal move-tree leaves and compare with known reference values."""

import unittest

from chess_game.board import START_FEN, Board
from chess_game.movegen import perft

CASES = [
    # (name, fen, [(depth, nodes), ...])
    ("start", START_FEN, [(1, 20), (2, 400), (3, 8902)]),
    ("kiwipete", "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1", [(1, 48), (2, 2039)]),
    ("en passant / pins", "8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1", [(1, 14), (2, 191), (3, 2812)]),
    ("promotions", "r3k2r/Pppp1ppp/1b3nbN/nP6/BBP1P3/q4N2/Pp1P2PP/R2Q1RK1 w kq - 0 1", [(1, 6), (2, 264), (3, 9467)]),
    ("position 5", "rnbq1k1r/pp1Pbppp/2p5/8/2B5/8/PPP1NnPP/RNBQK2R w KQ - 1 8", [(1, 44), (2, 1486)]),
]


class PerftTests(unittest.TestCase):
    def test_perft(self):
        for name, fen, expected in CASES:
            board = Board(fen)
            for depth, nodes in expected:
                with self.subTest(position=name, depth=depth):
                    self.assertEqual(perft(board, depth), nodes)
                    self.assertEqual(board.fen(), fen)


if __name__ == "__main__":
    unittest.main()
