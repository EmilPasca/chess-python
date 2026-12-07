"""Move generation: attack detection, pseudo-legal moves, legal-move filter."""

from __future__ import annotations

from .board import (
    BK,
    BLACK,
    BQ,
    CASTLE,
    DOUBLE_PUSH,
    EN_PASSANT,
    NORMAL,
    PROMOTION_PIECES,
    WHITE,
    WK,
    WQ,
    Board,
    Move,
)


def _targets(sq: int, deltas) -> list[int]:
    f, r = sq & 7, sq >> 3
    out = []
    for df, dr in deltas:
        nf, nr = f + df, r + dr
        if 0 <= nf < 8 and 0 <= nr < 8:
            out.append(nr * 8 + nf)
    return out


def _ray(sq: int, df: int, dr: int) -> list[int]:
    f, r = sq & 7, sq >> 3
    out = []
    f, r = f + df, r + dr
    while 0 <= f < 8 and 0 <= r < 8:
        out.append(r * 8 + f)
        f, r = f + df, r + dr
    return out


_KNIGHT_D = [(1, 2), (2, 1), (2, -1), (1, -2), (-1, -2), (-2, -1), (-2, 1), (-1, 2)]
_KING_D = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]
_ORTHO_D = [(1, 0), (-1, 0), (0, 1), (0, -1)]
_DIAG_D = [(1, 1), (1, -1), (-1, 1), (-1, -1)]

KNIGHT_TARGETS = [_targets(sq, _KNIGHT_D) for sq in range(64)]
KING_TARGETS = [_targets(sq, _KING_D) for sq in range(64)]
ORTHO_RAYS = [[r for r in (_ray(sq, *d) for d in _ORTHO_D) if r] for sq in range(64)]
DIAG_RAYS = [[r for r in (_ray(sq, *d) for d in _DIAG_D) if r] for sq in range(64)]
# Squares a pawn of the given colour on sq attacks.
PAWN_ATTACKS = {
    WHITE: [_targets(sq, [(-1, 1), (1, 1)]) for sq in range(64)],
    BLACK: [_targets(sq, [(-1, -1), (1, -1)]) for sq in range(64)],
}

_PIECES = {
    WHITE: ("P", "N", "B", "R", "Q", "K"),
    BLACK: ("p", "n", "b", "r", "q", "k"),
}


def is_square_attacked(board: Board, sq: int, by: str) -> bool:
    """True if any piece of colour `by` attacks square `sq`."""
    s = board.squares
    P, N, B, R, Q, K = _PIECES[by]
    # A pawn of `by` attacks sq from the squares a pawn of the other colour on sq would attack.
    for p in PAWN_ATTACKS[BLACK if by == WHITE else WHITE][sq]:
        if s[p] == P:
            return True
    for p in KNIGHT_TARGETS[sq]:
        if s[p] == N:
            return True
    for p in KING_TARGETS[sq]:
        if s[p] == K:
            return True
    for ray in ORTHO_RAYS[sq]:
        for p in ray:
            x = s[p]
            if x is not None:
                if x == R or x == Q:
                    return True
                break
    for ray in DIAG_RAYS[sq]:
        for p in ray:
            x = s[p]
            if x is not None:
                if x == B or x == Q:
                    return True
                break
    return False


def in_check(board: Board, color: str | None = None) -> bool:
    color = color or board.side
    ksq = board.king_sq[color]
    return ksq >= 0 and is_square_attacked(board, ksq, BLACK if color == WHITE else WHITE)


def _add_pawn_move(moves: list, frm: int, to: int, promo_rank: int) -> None:
    if to >> 3 == promo_rank:
        for p in PROMOTION_PIECES:
            moves.append(Move(frm, to, p, NORMAL))
    else:
        moves.append(Move(frm, to))


def pseudo_legal_moves(board: Board, captures_only: bool = False) -> list[Move]:
    """Moves that follow piece movement rules, ignoring own-king safety.

    Castling is fully checked here (path empty, king's squares not attacked).
    With captures_only, only captures and promotions are returned.
    """
    s = board.squares
    side = board.side
    white = side == WHITE
    enemy = BLACK if white else WHITE
    moves: list[Move] = []
    fwd = 8 if white else -8
    start_rank = 1 if white else 6
    promo_rank = 7 if white else 0
    pawn_att = PAWN_ATTACKS[side]
    for frm in range(64):
        p = s[frm]
        if p is None or p.isupper() != white:
            continue
        t = p.upper()
        if t == "P":
            to = frm + fwd
            if s[to] is None and (not captures_only or to >> 3 == promo_rank):
                _add_pawn_move(moves, frm, to, promo_rank)
                if not captures_only and frm >> 3 == start_rank and s[to + fwd] is None:
                    moves.append(Move(frm, to + fwd, None, DOUBLE_PUSH))
            for to in pawn_att[frm]:
                x = s[to]
                if x is not None:
                    if x.isupper() != white:
                        _add_pawn_move(moves, frm, to, promo_rank)
                elif to == board.ep:
                    moves.append(Move(frm, to, None, EN_PASSANT))
        elif t == "N" or t == "K":
            for to in (KNIGHT_TARGETS if t == "N" else KING_TARGETS)[frm]:
                x = s[to]
                if x is None:
                    if not captures_only:
                        moves.append(Move(frm, to))
                elif x.isupper() != white:
                    moves.append(Move(frm, to))
        else:
            rays = ORTHO_RAYS[frm] if t == "R" else DIAG_RAYS[frm] if t == "B" else ORTHO_RAYS[frm] + DIAG_RAYS[frm]
            for ray in rays:
                for to in ray:
                    x = s[to]
                    if x is None:
                        if not captures_only:
                            moves.append(Move(frm, to))
                    else:
                        if x.isupper() != white:
                            moves.append(Move(frm, to))
                        break
    if not captures_only:
        _castling_moves(board, moves, white, enemy)
    return moves


def _castling_moves(board: Board, moves: list, white: bool, enemy: str) -> None:
    s = board.squares
    base = 0 if white else 56
    king, rook = ("K", "R") if white else ("k", "r")
    k_right, q_right = (WK, WQ) if white else (BK, BQ)
    e = base + 4
    if s[e] != king or not board.castling & (k_right | q_right):
        return
    if is_square_attacked(board, e, enemy):
        return
    if (
        board.castling & k_right
        and s[base + 7] == rook
        and s[base + 5] is None
        and s[base + 6] is None
        and not is_square_attacked(board, base + 5, enemy)
        and not is_square_attacked(board, base + 6, enemy)
    ):
        moves.append(Move(e, base + 6, None, CASTLE))
    if (
        board.castling & q_right
        and s[base] == rook
        and s[base + 1] is None
        and s[base + 2] is None
        and s[base + 3] is None
        and not is_square_attacked(board, base + 3, enemy)
        and not is_square_attacked(board, base + 2, enemy)
    ):
        moves.append(Move(e, base + 2, None, CASTLE))


def legal_moves(board: Board) -> list[Move]:
    """All legal moves for the side to move."""
    mover = board.side
    enemy = BLACK if mover == WHITE else WHITE
    out = []
    for m in pseudo_legal_moves(board):
        board.make_move(m)
        if not is_square_attacked(board, board.king_sq[mover], enemy):
            out.append(m)
        board.unmake_move()
    return out


def perft(board: Board, depth: int) -> int:
    """Count leaf nodes of the legal move tree to the given depth."""
    if depth == 0:
        return 1
    moves = legal_moves(board)
    if depth == 1:
        return len(moves)
    total = 0
    for m in moves:
        board.make_move(m)
        total += perft(board, depth - 1)
        board.unmake_move()
    return total
