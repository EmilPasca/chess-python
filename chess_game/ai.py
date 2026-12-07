"""Computer opponent: evaluation and negamax alpha-beta search.

Pure Python with no third-party imports, so it can be tested without pygame.
"""

from __future__ import annotations

import random
import threading
import time
from enum import Enum
from typing import NamedTuple, Optional

from .board import BLACK, EN_PASSANT, WHITE, Board, Move
from .game import Game, position_key
from .movegen import in_check, is_square_attacked, pseudo_legal_moves

# ------------------------------------------------------------------ evaluation

PIECE_VALUES = {"P": 100, "N": 320, "B": 330, "R": 500, "Q": 900, "K": 0}

# Piece-square tables from White's point of view, rank 8 first (as seen on a
# diagram). Values from Tomasz Michniewski's "Simplified Evaluation Function".
_PST = {
    "P": [
        0, 0, 0, 0, 0, 0, 0, 0,
        50, 50, 50, 50, 50, 50, 50, 50,
        10, 10, 20, 30, 30, 20, 10, 10,
        5, 5, 10, 25, 25, 10, 5, 5,
        0, 0, 0, 20, 20, 0, 0, 0,
        5, -5, -10, 0, 0, -10, -5, 5,
        5, 10, 10, -20, -20, 10, 10, 5,
        0, 0, 0, 0, 0, 0, 0, 0,
    ],
    "N": [
        -50, -40, -30, -30, -30, -30, -40, -50,
        -40, -20, 0, 0, 0, 0, -20, -40,
        -30, 0, 10, 15, 15, 10, 0, -30,
        -30, 5, 15, 20, 20, 15, 5, -30,
        -30, 0, 15, 20, 20, 15, 0, -30,
        -30, 5, 10, 15, 15, 10, 5, -30,
        -40, -20, 0, 5, 5, 0, -20, -40,
        -50, -40, -30, -30, -30, -30, -40, -50,
    ],
    "B": [
        -20, -10, -10, -10, -10, -10, -10, -20,
        -10, 0, 0, 0, 0, 0, 0, -10,
        -10, 0, 5, 10, 10, 5, 0, -10,
        -10, 5, 5, 10, 10, 5, 5, -10,
        -10, 0, 10, 10, 10, 10, 0, -10,
        -10, 10, 10, 10, 10, 10, 10, -10,
        -10, 5, 0, 0, 0, 0, 5, -10,
        -20, -10, -10, -10, -10, -10, -10, -20,
    ],
    "R": [
        0, 0, 0, 0, 0, 0, 0, 0,
        5, 10, 10, 10, 10, 10, 10, 5,
        -5, 0, 0, 0, 0, 0, 0, -5,
        -5, 0, 0, 0, 0, 0, 0, -5,
        -5, 0, 0, 0, 0, 0, 0, -5,
        -5, 0, 0, 0, 0, 0, 0, -5,
        -5, 0, 0, 0, 0, 0, 0, -5,
        0, 0, 0, 5, 5, 0, 0, 0,
    ],
    "Q": [
        -20, -10, -10, -5, -5, -10, -10, -20,
        -10, 0, 0, 0, 0, 0, 0, -10,
        -10, 0, 5, 5, 5, 5, 0, -10,
        -5, 0, 5, 5, 5, 5, 0, -5,
        0, 0, 5, 5, 5, 5, 0, -5,
        -10, 5, 5, 5, 5, 5, 0, -10,
        -10, 0, 5, 0, 0, 0, 0, -10,
        -20, -10, -10, -5, -5, -10, -10, -20,
    ],
    "K": [  # middlegame: stay sheltered
        -30, -40, -40, -50, -50, -40, -40, -30,
        -30, -40, -40, -50, -50, -40, -40, -30,
        -30, -40, -40, -50, -50, -40, -40, -30,
        -30, -40, -40, -50, -50, -40, -40, -30,
        -20, -30, -30, -40, -40, -30, -30, -20,
        -10, -20, -20, -20, -20, -20, -20, -10,
        20, 20, 0, 0, 0, 0, 20, 20,
        20, 30, 10, 0, 0, 10, 30, 20,
    ],
    "K_END": [  # endgame: centralise
        -50, -40, -30, -20, -20, -30, -40, -50,
        -30, -20, -10, 0, 0, -10, -20, -30,
        -30, -10, 20, 30, 30, 20, -10, -30,
        -30, -10, 30, 40, 40, 30, -10, -30,
        -30, -10, 30, 40, 40, 30, -10, -30,
        -30, -10, 20, 30, 30, 20, -10, -30,
        -30, -30, 0, 0, 0, 0, -30, -30,
        -50, -30, -30, -30, -30, -30, -30, -50,
    ],
}


def _build_tables() -> dict:
    """Per-piece, per-square scores from White's point of view, material included."""
    tables = {}
    for key, pst in _PST.items():
        kind = key[0]
        value = PIECE_VALUES[kind]
        white = [0] * 64
        black = [0] * 64
        for sq in range(64):
            f, r = sq & 7, sq >> 3
            white[sq] = value + pst[(7 - r) * 8 + f]
            black[sq] = -(value + pst[r * 8 + f])
        tables[key] = white
        tables[key.lower() if key != "K_END" else "k_END"] = black
    return tables


_TABLES = _build_tables()
ENDGAME_MATERIAL = 2600  # non-pawn material of both sides, kings excluded


def evaluate(board: Board) -> int:
    """Static evaluation in centipawns from White's point of view."""
    score = 0
    non_pawn = 0
    kings = []
    t = _TABLES
    for sq, p in enumerate(board.squares):
        if p is None:
            continue
        if p == "K" or p == "k":
            kings.append((p, sq))
            continue
        score += t[p][sq]
        if p not in "Pp":
            non_pawn += PIECE_VALUES[p.upper()]
    end = non_pawn <= ENDGAME_MATERIAL
    for p, sq in kings:
        score += t[p + "_END"][sq] if end else t[p][sq]
    return score


# ---------------------------------------------------------------------- search

MATE = 100_000
INF = 1_000_000
MAX_QDEPTH = 8


class Level(str, Enum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class LevelConfig(NamedTuple):
    depth: int
    time_limit: float  # seconds
    random_margin: int  # centipawns; > 0 picks randomly among near-best moves


LEVELS = {
    Level.EASY: LevelConfig(depth=1, time_limit=4.0, random_margin=50),
    Level.MEDIUM: LevelConfig(depth=3, time_limit=4.0, random_margin=0),
    Level.HARD: LevelConfig(depth=4, time_limit=12.0, random_margin=0),
}


class _Timeout(Exception):
    pass


def _order_key(board: Board, m: Move) -> int:
    """MVV-LVA: most valuable victim first, least valuable attacker as tie-break."""
    s = board.squares
    score = 0
    if m.flag == EN_PASSANT:
        score = 10 * 100 - 100
    else:
        victim = s[m.to]
        if victim is not None:
            score = 10 * PIECE_VALUES[victim.upper()] - PIECE_VALUES[s[m.frm].upper()]
    if m.promotion:
        score += PIECE_VALUES[m.promotion.upper()] * 10
    return score


def _ordered(board: Board, moves: list[Move]) -> list[Move]:
    return sorted(moves, key=lambda m: _order_key(board, m), reverse=True)


class _Searcher:
    def __init__(self, board: Board, deadline: float, stop: Optional[threading.Event]) -> None:
        self.board = board
        self.deadline = deadline
        self.stop = stop
        self.nodes = 0

    def _tick(self) -> None:
        self.nodes += 1
        if self.nodes & 1023 == 0:
            time.sleep(0)  # let the GUI thread run
            if time.monotonic() > self.deadline or (self.stop is not None and self.stop.is_set()):
                raise _Timeout

    def _eval(self) -> int:
        e = evaluate(self.board)
        return e if self.board.side == WHITE else -e

    def quiesce(self, alpha: int, beta: int, qdepth: int) -> int:
        self._tick()
        stand = self._eval()
        if stand >= beta or qdepth >= MAX_QDEPTH:
            return stand
        if stand > alpha:
            alpha = stand
        b = self.board
        mover = b.side
        enemy = BLACK if mover == WHITE else WHITE
        for m in _ordered(b, pseudo_legal_moves(b, captures_only=True)):
            b.make_move(m)
            if is_square_attacked(b, b.king_sq[mover], enemy):
                b.unmake_move()
                continue
            score = -self.quiesce(-beta, -alpha, qdepth + 1)
            b.unmake_move()
            if score >= beta:
                return score
            if score > alpha:
                alpha = score
        return alpha

    def negamax(self, depth: int, alpha: int, beta: int, ply: int) -> int:
        self._tick()
        b = self.board
        if b.halfmove >= 100:
            return 0
        if depth <= 0:
            return self.quiesce(alpha, beta, 0)
        mover = b.side
        enemy = BLACK if mover == WHITE else WHITE
        best = -INF
        legal = 0
        for m in _ordered(b, pseudo_legal_moves(b)):
            b.make_move(m)
            if is_square_attacked(b, b.king_sq[mover], enemy):
                b.unmake_move()
                continue
            legal += 1
            score = -self.negamax(depth - 1, -beta, -alpha, ply + 1)
            b.unmake_move()
            if score > best:
                best = score
            if score > alpha:
                alpha = score
                if alpha >= beta:
                    break
        if legal == 0:
            return -MATE + ply if in_check(b) else 0
        return best

    def root(self, game: Game, moves: list[Move], depth: int, full_window: bool) -> list[tuple[Move, int]]:
        """Score each root move.

        With full_window every score is exact. Otherwise a move that is worse
        than the best so far gets only an upper bound, but that bound is kept
        strictly below the best score: the window's lower edge is one below
        alpha, so a move that merely fails low can never tie with the real best
        (and a genuine tie is still reported exactly).
        """
        b = self.board
        alpha = -INF
        scored = []
        for m in moves:
            b.make_move(m)
            if game.repetitions.get(position_key(b), 0) >= 2:
                score = 0  # this move would allow a draw by threefold repetition
            else:
                beta_child = INF if full_window else -(alpha - 1)
                score = -self.negamax(depth - 1, -INF, beta_child, 1)
            b.unmake_move()
            scored.append((m, score))
            if score > alpha:
                alpha = score
        return scored


def choose_move(
    game: Game,
    level: Level | str = Level.MEDIUM,
    stop: Optional[threading.Event] = None,
    rng: Optional[random.Random] = None,
) -> Optional[Move]:
    """Pick a move for the side to move, or None if the game is over or the
    search was stopped through `stop`."""
    if game.is_over():
        return None
    cfg = LEVELS[Level(level)]
    rng = rng or random.Random()
    moves = _ordered(game.board, game.legal_moves())
    if len(moves) == 1:
        return moves[0]
    searcher = _Searcher(game.board.copy(), time.monotonic() + cfg.time_limit, stop)
    best = moves[0]
    for depth in range(1, cfg.depth + 1):
        try:
            scored = searcher.root(game, moves, depth, full_window=cfg.random_margin > 0)
        except _Timeout:
            break  # keep the best move of the last completed depth
        top = max(score for _, score in scored)
        if cfg.random_margin > 0:
            best = rng.choice([m for m, s in scored if s >= top - cfg.random_margin])
        else:
            # Among equal scores prefer captures and promotions: otherwise a
            # win the search sees anyway (e.g. a promotion found by quiescence
            # one move later) can be postponed forever.
            best = max((m for m, s in scored if s == top), key=lambda m: _order_key(game.board, m))
        # Search the best move first at the next depth.
        moves = [best] + [m for m in moves if m != best]
        if top >= MATE - 100:
            break  # a forced mate was found; searching deeper cannot improve it
    if stop is not None and stop.is_set():
        return None
    return best
