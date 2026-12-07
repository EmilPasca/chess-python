"""Game: move history, legality checks, undo, and game-ending conditions."""

from __future__ import annotations

from collections import Counter
from typing import NamedTuple, Optional, Union

from .board import BLACK, EN_PASSANT, START_FEN, WHITE, Board, Move
from .movegen import in_check, legal_moves


class IllegalMoveError(ValueError):
    """Raised when a move is not legal in the current position."""


class GameResult(NamedTuple):
    score: str  # "1-0", "0-1" or "1/2-1/2"
    reason: str  # "checkmate", "stalemate", "fifty-move rule", ...
    winner: Optional[str]  # WHITE, BLACK or None for a draw

    def describe(self) -> str:
        if self.winner is None:
            return f"Draw by {self.reason}"
        name = "White" if self.winner == WHITE else "Black"
        return f"{self.reason.capitalize()} — {name} wins"


def position_key(board: Board) -> tuple:
    """Key for repetition: placement, side to move, castling rights and the
    en passant square, the last only when an en passant capture is legal."""
    ep = None
    if board.ep is not None and any(m.flag == EN_PASSANT for m in legal_moves(board)):
        ep = board.ep
    return (tuple(board.squares), board.side, board.castling, ep)


def insufficient_material(board: Board) -> bool:
    """True when neither side can possibly checkmate: K v K, K+minor v K,
    or only bishops left, all on squares of one colour."""
    knights = 0
    bishop_colours = set()
    for sq, p in enumerate(board.squares):
        if p is None or p in "Kk":
            continue
        if p in "PpRrQq":
            return False
        if p in "Nn":
            knights += 1
        else:
            bishop_colours.add(((sq & 7) + (sq >> 3)) & 1)
    if knights == 0:
        return len(bishop_colours) <= 1
    return knights == 1 and not bishop_colours


class Game:
    def __init__(self, fen: str = START_FEN) -> None:
        self.board = Board(fen)
        self.moves: list[Move] = []
        self._legal: Optional[list[Move]] = None
        key = position_key(self.board)
        self._keys: list[tuple] = [key]
        self.repetitions: Counter = Counter({key: 1})

    # -------------------------------------------------------------- queries
    @property
    def turn(self) -> str:
        return self.board.side

    def legal_moves(self) -> list[Move]:
        if self._legal is None:
            self._legal = legal_moves(self.board)
        return list(self._legal)

    def legal_moves_from(self, sq: int) -> list[Move]:
        return [m for m in self.legal_moves() if m.frm == sq]

    def is_check(self) -> bool:
        return in_check(self.board)

    def find_move(self, uci: str) -> Optional[Move]:
        uci = uci.strip().lower()
        return next((m for m in self.legal_moves() if m.uci() == uci), None)

    @property
    def last_move(self) -> Optional[Move]:
        return self.moves[-1] if self.moves else None

    def result(self) -> Optional[GameResult]:
        """None while the game is in progress, otherwise the result."""
        if not self.legal_moves():
            if self.is_check():
                winner = BLACK if self.turn == WHITE else WHITE
                return GameResult("1-0" if winner == WHITE else "0-1", "checkmate", winner)
            return GameResult("1/2-1/2", "stalemate", None)
        if insufficient_material(self.board):
            return GameResult("1/2-1/2", "insufficient material", None)
        if self.board.halfmove >= 100:
            return GameResult("1/2-1/2", "fifty-move rule", None)
        if self.repetitions[self._keys[-1]] >= 3:
            return GameResult("1/2-1/2", "threefold repetition", None)
        return None

    def is_over(self) -> bool:
        return self.result() is not None

    # -------------------------------------------------------------- actions
    def push(self, move: Union[Move, str]) -> Move:
        """Play a legal move given as a Move or UCI string ("e2e4", "a7a8q").

        Raises IllegalMoveError and leaves the game unchanged otherwise."""
        uci = move if isinstance(move, str) else move.uci()
        if self.is_over():
            raise IllegalMoveError(f"game is over: {uci}")
        m = self.find_move(uci)
        if m is None:
            raise IllegalMoveError(f"illegal move: {uci}")
        self.board.make_move(m)
        self.moves.append(m)
        self._legal = None
        key = position_key(self.board)
        self._keys.append(key)
        self.repetitions[key] += 1
        return m

    def undo(self) -> Optional[Move]:
        """Take back the last move; returns it, or None if there is none."""
        if not self.moves:
            return None
        key = self._keys.pop()
        self.repetitions[key] -= 1
        if self.repetitions[key] <= 0:
            del self.repetitions[key]
        self.board.unmake_move()
        self._legal = None
        return self.moves.pop()

    def fen(self) -> str:
        return self.board.fen()

    def copy(self) -> "Game":
        """Independent snapshot, safe to hand to another thread."""
        g = Game.__new__(Game)
        g.board = self.board.copy()
        g.moves = list(self.moves)
        g._legal = None
        g._keys = list(self._keys)
        g.repetitions = Counter(self.repetitions)
        return g
