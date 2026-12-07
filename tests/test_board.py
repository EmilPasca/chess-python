import unittest

from chess_game.board import (
    BLACK,
    START_FEN,
    WHITE,
    Board,
    Move,
    square,
    square_name,
)
from chess_game.movegen import pseudo_legal_moves

KIWIPETE = "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1"
EP_POS = "rnbqkbnr/ppp1p1pp/8/3pPp2/8/8/PPPP1PPP/RNBQKBNR w KQkq f6 0 3"
PROMO_POS = "r3k2r/Pppp1ppp/1b3nbN/nP6/BBP1P3/q4N2/Pp1P2PP/R2Q1RK1 w kq - 0 1"
ENDGAME = "8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1"


class SquareTests(unittest.TestCase):
    def test_e4_round_trip(self):
        self.assertEqual(square("e4"), 28)
        self.assertEqual(square_name(28), "e4")

    def test_corners(self):
        self.assertEqual(square("a1"), 0)
        self.assertEqual(square("h8"), 63)
        for sq in range(64):
            self.assertEqual(square(square_name(sq)), sq)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            square("i9")

    def test_move_uci(self):
        self.assertEqual(Move(square("e2"), square("e4")).uci(), "e2e4")
        self.assertEqual(Move(square("a7"), square("a8"), "n").uci(), "a7a8n")


class FenTests(unittest.TestCase):
    def test_default_is_start(self):
        b = Board()
        self.assertEqual(b.fen(), START_FEN)
        self.assertEqual(b.side, WHITE)
        self.assertEqual(b.piece_at(square("e1")), "K")
        self.assertEqual(b.piece_at(square("d8")), "q")

    def test_round_trip(self):
        for fen in (START_FEN, KIWIPETE, EP_POS, PROMO_POS, ENDGAME):
            self.assertEqual(Board(fen).fen(), fen)

    def test_invalid_fen(self):
        for bad in ("", "8/8/8 w - -", "rnbqkbnr/ppppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"):
            with self.assertRaises(ValueError):
                Board(bad)


class MakeUnmakeTests(unittest.TestCase):
    def test_every_move_restores_fen(self):
        for fen in (START_FEN, KIWIPETE, EP_POS, PROMO_POS, ENDGAME):
            b = Board(fen)
            for m in pseudo_legal_moves(b):
                b.make_move(m)
                b.unmake_move()
                self.assertEqual(b.fen(), fen, m.uci())

    def test_two_ply_restores_fen(self):
        b = Board(KIWIPETE)
        for m in pseudo_legal_moves(b):
            b.make_move(m)
            for r in pseudo_legal_moves(b):
                b.make_move(r)
                b.unmake_move()
            b.unmake_move()
        self.assertEqual(b.fen(), KIWIPETE)

    def test_state_updates(self):
        b = Board()
        b.make_move(Move(square("e2"), square("e4"), None, 1))
        self.assertEqual(b.ep, square("e3"))
        self.assertEqual(b.side, BLACK)
        self.assertEqual(b.halfmove, 0)
        b.make_move(Move(square("g8"), square("f6")))
        self.assertIsNone(b.ep)
        self.assertEqual(b.halfmove, 1)
        self.assertEqual(b.fullmove, 2)

    def test_rook_captured_on_home_square_removes_right(self):
        b = Board("r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1")
        b.make_move(Move(square("a1"), square("a8")))
        self.assertEqual(b.fen().split()[2], "Kk")
        b.unmake_move()
        self.assertEqual(b.fen().split()[2], "KQkq")


if __name__ == "__main__":
    unittest.main()
