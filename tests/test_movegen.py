import unittest

from chess_game.board import BLACK, CASTLE, EN_PASSANT, WHITE, Board, square
from chess_game.movegen import in_check, is_square_attacked, legal_moves, pseudo_legal_moves


def targets(board, frm):
    return sorted(m.uci()[2:] for m in legal_moves(board) if m.frm == square(frm))


class AttackTests(unittest.TestCase):
    def test_pawn_attacks(self):
        b = Board("4k3/8/8/8/4P3/8/8/4K3 w - - 0 1")
        self.assertTrue(is_square_attacked(b, square("d5"), WHITE))
        self.assertTrue(is_square_attacked(b, square("f5"), WHITE))
        self.assertFalse(is_square_attacked(b, square("e5"), WHITE))

    def test_slider_blocked(self):
        b = Board("4k3/8/8/8/R2p4/8/8/4K3 w - - 0 1")
        self.assertTrue(is_square_attacked(b, square("d4"), WHITE))
        self.assertFalse(is_square_attacked(b, square("e4"), WHITE))

    def test_check(self):
        b = Board("4r1k1/8/8/8/8/8/8/4K3 w - - 0 1")
        self.assertTrue(in_check(b))
        self.assertFalse(in_check(b, BLACK))


class PieceMoveTests(unittest.TestCase):
    def test_start_has_20_moves(self):
        self.assertEqual(len(legal_moves(Board())), 20)

    def test_pawn_single_and_double(self):
        self.assertEqual(targets(Board(), "e2"), ["e3", "e4"])

    def test_pawn_blocked(self):
        b = Board("4k3/8/8/8/8/4n3/4P3/4K3 w - - 0 1")
        self.assertEqual(targets(b, "e2"), [])

    def test_knight(self):
        b = Board("4k3/8/8/8/3N4/8/8/4K3 w - - 0 1")
        self.assertEqual(len(targets(b, "d4")), 8)

    def test_bishop(self):
        b = Board("4k3/8/8/8/3B4/8/8/4K3 w - - 0 1")
        self.assertEqual(len(targets(b, "d4")), 13)

    def test_rook(self):
        b = Board("4k3/8/8/8/3R4/8/8/4K3 w - - 0 1")
        self.assertEqual(len(targets(b, "d4")), 14)

    def test_queen(self):
        b = Board("4k3/8/8/8/3Q4/8/8/4K3 w - - 0 1")
        self.assertEqual(len(targets(b, "d4")), 27)

    def test_king(self):
        b = Board("4k3/8/8/8/3K4/8/8/8 w - - 0 1")
        self.assertEqual(len(targets(b, "d4")), 8)

    def test_promotions(self):
        b = Board("8/P3k3/8/8/8/8/8/4K3 w - - 0 1")
        self.assertEqual(sorted(m.uci() for m in legal_moves(b) if m.frm == square("a7")),
                         ["a7a8b", "a7a8n", "a7a8q", "a7a8r"])

    def test_en_passant(self):
        b = Board("4k3/3p4/8/4P3/8/8/8/4K3 b - - 0 1")
        b.make_move(next(m for m in legal_moves(b) if m.uci() == "d7d5"))
        ep = [m for m in legal_moves(b) if m.flag == EN_PASSANT]
        self.assertEqual([m.uci() for m in ep], ["e5d6"])
        b.make_move(ep[0])
        self.assertIsNone(b.piece_at(square("d5")))
        self.assertEqual(b.piece_at(square("d6")), "P")

    def test_en_passant_expires(self):
        b = Board("4k3/3p4/8/4P3/8/8/8/4K2N b - - 0 1")
        play = lambda u: b.make_move(next(m for m in legal_moves(b) if m.uci() == u))
        play("d7d5")
        play("h1g3")
        play("e8e7")
        self.assertFalse(any(m.flag == EN_PASSANT for m in legal_moves(b)))


class CastlingAndLegalityTests(unittest.TestCase):
    def castles(self, fen):
        return sorted(m.uci() for m in legal_moves(Board(fen)) if m.flag == CASTLE)

    def test_both_sides(self):
        self.assertEqual(self.castles("r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1"), ["e1c1", "e1g1"])

    def test_kingside_result(self):
        b = Board("r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1")
        b.make_move(next(m for m in legal_moves(b) if m.uci() == "e1g1"))
        self.assertEqual(b.piece_at(square("g1")), "K")
        self.assertEqual(b.piece_at(square("f1")), "R")
        self.assertIsNone(b.piece_at(square("h1")))
        self.assertEqual(b.fen().split()[2], "kq")

    def test_through_check(self):
        # Black rook on f8 attacks f1.
        self.assertEqual(self.castles("4kr2/8/8/8/8/8/8/R3K2R w KQ - 0 1"), ["e1c1"])

    def test_in_check(self):
        self.assertEqual(self.castles("4r1k1/8/8/8/8/8/8/R3K2R w KQ - 0 1"), [])

    def test_blocked(self):
        self.assertEqual(self.castles("4k3/8/8/8/8/8/8/RN2K1NR w KQ - 0 1"), [])

    def test_queenside_b_file_attacked_is_allowed(self):
        self.assertEqual(self.castles("1r2k3/8/8/8/8/8/8/R3K3 w Q - 0 1"), ["e1c1"])

    def test_rook_moved(self):
        b = Board("4k3/8/8/8/8/8/8/R3K2R w KQ - 0 1")
        b.make_move(next(m for m in legal_moves(b) if m.uci() == "h1h2"))
        b.make_move(next(m for m in legal_moves(b) if m.uci() == "e8d8"))
        b.make_move(next(m for m in legal_moves(b) if m.uci() == "h2h1"))
        b.make_move(next(m for m in legal_moves(b) if m.uci() == "d8e8"))
        self.assertEqual(sorted(m.uci() for m in legal_moves(b) if m.flag == CASTLE), ["e1c1"])

    def test_rook_captured(self):
        b = Board("4k3/8/8/8/8/8/6b1/R3K2R b KQ - 0 1")
        b.make_move(next(m for m in legal_moves(b) if m.uci() == "g2h1"))
        b.make_move(next(m for m in legal_moves(b) if m.uci() == "a1a2"))
        b.make_move(next(m for m in legal_moves(b) if m.uci() == "e8d8"))
        self.assertFalse(any(m.flag == CASTLE for m in legal_moves(b)))

    def test_pinned_bishop(self):
        b = Board("4r1k1/8/8/8/8/8/4B3/4K3 w - - 0 1")
        self.assertEqual(targets(b, "e2"), [])

    def test_must_escape_check(self):
        b = Board("4r1k1/8/8/8/8/8/8/R3K3 w - - 0 1")
        for m in legal_moves(b):
            b.make_move(m)
            self.assertFalse(in_check(b, WHITE), m.uci())
            b.unmake_move()

    def test_illegal_ignores_pseudo(self):
        b = Board("4r1k1/8/8/8/8/8/4B3/4K3 w - - 0 1")
        self.assertGreater(len(pseudo_legal_moves(b)), len(legal_moves(b)))


if __name__ == "__main__":
    unittest.main()
