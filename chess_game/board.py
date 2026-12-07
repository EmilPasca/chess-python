"""Board representation: a 64-square mailbox, FEN, and exact make/unmake.

Square 0 is a1, square 7 is h1, square 63 is h8. A piece is a one-character
string ("P", "n", ...), uppercase for White, or None for an empty square.
"""

from __future__ import annotations

from typing import NamedTuple, Optional

WHITE = "w"
BLACK = "b"

# Castling-right bits.
WK, WQ, BK, BQ = 1, 2, 4, 8

# Move flags.
NORMAL, DOUBLE_PUSH, EN_PASSANT, CASTLE = 0, 1, 2, 3

FILES = "abcdefgh"
START_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
PROMOTION_PIECES = ("q", "r", "b", "n")

# Rights kept when a piece moves from or to each square.
_ALL_RIGHTS = WK | WQ | BK | BQ
CASTLE_MASK = [_ALL_RIGHTS] * 64
CASTLE_MASK[0] &= ~WQ
CASTLE_MASK[7] &= ~WK
CASTLE_MASK[4] &= ~(WK | WQ)
CASTLE_MASK[56] &= ~BQ
CASTLE_MASK[63] &= ~BK
CASTLE_MASK[60] &= ~(BK | BQ)


def opponent(color: str) -> str:
    return BLACK if color == WHITE else WHITE


def square(name: str) -> int:
    """'e4' -> 28."""
    if len(name) != 2 or name[0] not in FILES or name[1] not in "12345678":
        raise ValueError(f"invalid square name: {name!r}")
    return FILES.index(name[0]) + 8 * (int(name[1]) - 1)


def square_name(sq: int) -> str:
    """28 -> 'e4'."""
    if not 0 <= sq < 64:
        raise ValueError(f"invalid square index: {sq}")
    return FILES[sq & 7] + str((sq >> 3) + 1)


def color_of(piece: str) -> str:
    return WHITE if piece.isupper() else BLACK


class Move(NamedTuple):
    frm: int
    to: int
    promotion: Optional[str] = None  # 'q', 'r', 'b' or 'n'
    flag: int = NORMAL

    def uci(self) -> str:
        return square_name(self.frm) + square_name(self.to) + (self.promotion or "")

    def __str__(self) -> str:
        return self.uci()


class Board:
    def __init__(self, fen: str = START_FEN) -> None:
        self.squares: list[Optional[str]] = [None] * 64
        self.side = WHITE
        self.castling = 0
        self.ep: Optional[int] = None
        self.halfmove = 0
        self.fullmove = 1
        self.king_sq = {WHITE: -1, BLACK: -1}
        self._undo: list[tuple] = []
        self.set_fen(fen)

    # ------------------------------------------------------------------ FEN
    def set_fen(self, fen: str) -> None:
        parts = fen.split()
        if len(parts) < 4:
            raise ValueError(f"invalid FEN: {fen!r}")
        rows = parts[0].split("/")
        if len(rows) != 8:
            raise ValueError(f"invalid FEN placement: {parts[0]!r}")
        squares: list[Optional[str]] = [None] * 64
        for i, row in enumerate(rows):
            rank = 7 - i
            file = 0
            for ch in row:
                if ch.isdigit():
                    file += int(ch)
                elif ch in "PNBRQKpnbrqk":
                    if file > 7:
                        raise ValueError(f"invalid FEN row: {row!r}")
                    squares[rank * 8 + file] = ch
                    file += 1
                else:
                    raise ValueError(f"invalid FEN character: {ch!r}")
            if file != 8:
                raise ValueError(f"invalid FEN row: {row!r}")
        if parts[1] not in (WHITE, BLACK):
            raise ValueError(f"invalid side to move: {parts[1]!r}")
        castling = 0
        if parts[2] != "-":
            for ch in parts[2]:
                castling |= {"K": WK, "Q": WQ, "k": BK, "q": BQ}[ch]
        self.squares = squares
        self.side = parts[1]
        self.castling = castling
        self.ep = None if parts[3] == "-" else square(parts[3])
        self.halfmove = int(parts[4]) if len(parts) > 4 else 0
        self.fullmove = int(parts[5]) if len(parts) > 5 else 1
        self.king_sq = {WHITE: -1, BLACK: -1}
        for sq, p in enumerate(squares):
            if p == "K":
                self.king_sq[WHITE] = sq
            elif p == "k":
                self.king_sq[BLACK] = sq
        self._undo = []

    def fen(self) -> str:
        rows = []
        for rank in range(7, -1, -1):
            row, empty = "", 0
            for file in range(8):
                p = self.squares[rank * 8 + file]
                if p is None:
                    empty += 1
                else:
                    if empty:
                        row += str(empty)
                        empty = 0
                    row += p
            if empty:
                row += str(empty)
            rows.append(row)
        rights = "".join(c for bit, c in ((WK, "K"), (WQ, "Q"), (BK, "k"), (BQ, "q")) if self.castling & bit)
        ep = square_name(self.ep) if self.ep is not None else "-"
        return f"{'/'.join(rows)} {self.side} {rights or '-'} {ep} {self.halfmove} {self.fullmove}"

    # ------------------------------------------------------------ make/unmake
    def make_move(self, m: Move) -> None:
        """Play a move. The move is assumed to be at least pseudo-legal."""
        s = self.squares
        piece = s[m.frm]
        captured = s[m.to]
        self._undo.append((m, captured, self.castling, self.ep, self.halfmove, self.fullmove))
        s[m.to] = piece
        s[m.frm] = None
        white = self.side == WHITE
        if m.flag == EN_PASSANT:
            cap_sq = m.to - 8 if white else m.to + 8
            # Remember the captured pawn in the undo record.
            self._undo[-1] = (m, s[cap_sq], self.castling, self.ep, self.halfmove, self.fullmove)
            captured = s[cap_sq]
            s[cap_sq] = None
        elif m.flag == CASTLE:
            if m.to > m.frm:  # kingside
                s[m.frm + 1], s[m.frm + 3] = s[m.frm + 3], None
            else:
                s[m.frm - 1], s[m.frm - 4] = s[m.frm - 4], None
        if m.promotion:
            s[m.to] = m.promotion.upper() if white else m.promotion
        if piece == "K" or piece == "k":
            self.king_sq[self.side] = m.to
        self.ep = (m.frm + m.to) // 2 if m.flag == DOUBLE_PUSH else None
        self.halfmove = 0 if (piece == "P" or piece == "p" or captured is not None) else self.halfmove + 1
        self.castling &= CASTLE_MASK[m.frm] & CASTLE_MASK[m.to]
        if not white:
            self.fullmove += 1
        self.side = BLACK if white else WHITE

    def unmake_move(self) -> Move:
        """Take back the last move made with make_move and return it."""
        m, captured, castling, ep, halfmove, fullmove = self._undo.pop()
        s = self.squares
        self.side = BLACK if self.side == WHITE else WHITE
        white = self.side == WHITE
        piece = s[m.to]
        if m.promotion:
            piece = "P" if white else "p"
        s[m.frm] = piece
        if m.flag == EN_PASSANT:
            s[m.to] = None
            s[m.to - 8 if white else m.to + 8] = captured
        else:
            s[m.to] = captured
        if m.flag == CASTLE:
            if m.to > m.frm:
                s[m.frm + 3], s[m.frm + 1] = s[m.frm + 1], None
            else:
                s[m.frm - 4], s[m.frm - 1] = s[m.frm - 1], None
        if piece == "K" or piece == "k":
            self.king_sq[self.side] = m.frm
        self.castling, self.ep, self.halfmove, self.fullmove = castling, ep, halfmove, fullmove
        return m

    # ----------------------------------------------------------------- misc
    def copy(self) -> "Board":
        b = Board.__new__(Board)
        b.squares = self.squares[:]
        b.side = self.side
        b.castling = self.castling
        b.ep = self.ep
        b.halfmove = self.halfmove
        b.fullmove = self.fullmove
        b.king_sq = dict(self.king_sq)
        b._undo = self._undo[:]
        return b

    def piece_at(self, sq: int) -> Optional[str]:
        return self.squares[sq]

    def __str__(self) -> str:
        lines = []
        for rank in range(7, -1, -1):
            lines.append(" ".join(self.squares[rank * 8 + f] or "." for f in range(8)))
        return "\n".join(lines)
