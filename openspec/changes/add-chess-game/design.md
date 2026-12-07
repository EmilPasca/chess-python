# Design

## Context

This is a greenfield project: `/mnt/sda2/Project/Lab10` holds only OpenSpec scaffolding. The target is Python 3.12. uv 0.6.1 is installed. pygame is not installed yet and will be added with `uv add`. See proposal.md for scope; requirements are in `specs/chess-rules`, `specs/chess-ai` and `specs/chess-gui`.

## Goals / Non-Goals

**Goals:**
- Keep the engine (rules), the AI and the GUI separate. The engine and AI must be testable without pygame or a display.
- Make move generation correct enough to pass the standard perft counts.
- Keep the GUI responsive while the AI searches.

**Non-Goals:**
- Engine strength beyond a casual opponent. There are no bitboards, transposition-table tuning or opening books.
- Image or sound assets. The pieces are drawn with fonts.

## Decisions

### Package layout
```
main.py                  # entry point: uv run main.py
chess_game/
  __init__.py
  board.py               # Board, Move, piece constants, FEN, make/unmake
  movegen.py             # pseudo-legal + legal generation, attack detection
  game.py                # Game: move history, result/termination, repetition
  ai.py                  # evaluation + search
  gui/
    __init__.py
    app.py               # main loop, state machine (setup / playing / game over)
    render.py            # board, pieces, highlights, overlays
    widgets.py           # buttons, promotion dialog
tests/
  test_rules.py, test_perft.py, test_ai.py
pyproject.toml           # project metadata; requires-python >=3.12; pygame>=2.5
uv.lock                  # committed lock file
.python-version          # 3.12
```
**Why:** the one-way dependencies (gui → game/ai → board/movegen) keep pygame out of the logic and the tests.

### Project management with uv
Create the project with `uv init --app` and set `requires-python = ">=3.12"`. Add pygame with `uv add "pygame>=2.5"`, which records it in `pyproject.toml` and pins it in `uv.lock`. Commit `uv.lock` so every install is identical. uv creates and manages `.venv`, which is not committed. Run every command through `uv run`: `uv run main.py` for the game and `uv run python -m unittest discover tests` for the tests. Tests use the standard library's `unittest`, so no dev dependency group is needed yet.
**Alternatives:** pip with `requirements.txt` has no lock file and needs a manually managed virtual environment. Poetry is slower and is not installed.

### Board representation: a flat 64-element list (mailbox)
Square 0 is a1 and square 63 is h8. A piece is a one-character string (`"P"`, `"n"`, …) or `None`; uppercase is White. The state also tracks the side to move, the castling rights as a set or bitmask, the en passant square, the halfmove clock and the fullmove number. FEN parsing and output are included, because they make tests easy to write.
**Alternatives:** bitboards are faster but much harder to get right and read. A 0x88 board makes off-board checks a little cheaper. The mailbox is fast enough for a depth-4 search in Python and is the easiest to debug.

### Legal moves: pseudo-legal generation plus king-safety filter
Generate pseudo-legal moves, make each one, reject it if the mover's king is attacked, then unmake it. Castling checks that the king's start, transit and destination squares are not attacked. `make_move` pushes an undo record (captured piece, previous castling rights, en passant square and halfmove clock), so `unmake_move` is exact. Both the AI search and the GUI undo button use this.
**Why:** it is simple and obviously correct. Perft tests (depth 3 from the start position, and the "Kiwipete" position at depth 2–3) protect against regressions.

### Repetition detection: position keys
After each move, record a hashable key built from the placement, side to move, castling rights and en passant square in a `Counter`. Include the en passant square only if a legal en passant capture exists, so that the result matches FIDE rules. Zobrist hashing is deferred because a tuple or string key is fast enough here.

### Game-over evaluation lives in `Game`
`Game.result()` returns `None`, or a value such as `("1-0", "checkmate")` or `("1/2-1/2", "stalemate" | "fifty-move rule" | "threefold repetition" | "insufficient material")`. It checks, in order: no legal moves, then insufficient material (K v K, K+minor v K, and K+B v K+B with both bishops on the same colour), then the fifty-move rule, then repetition. Draws end the game automatically; no draw claim is needed.

### AI: negamax with alpha-beta, iterative deepening and a time limit
- **Evaluation:** material (P=100, N=320, B=330, R=500, Q=900) plus piece-square tables, with a separate king table for the endgame. Checkmate scores ±(MATE − ply) so the AI prefers faster mates.
- **Search:** negamax with alpha-beta pruning; move ordering by captures (MVV-LVA), then promotions, then the rest; and a short quiescence search over captures to avoid horizon blunders.
- **Levels:** Easy uses depth 1 and picks randomly among moves within about 50 centipawns of the best. Medium uses depth 3 and Hard depth 4. Iterative deepening stops when the time budget runs out (4 s for Medium, 12 s for Hard), and the AI then plays the best move from the last completed depth. This guarantees the response times in the spec.
- **Promotions:** the AI considers all four promotion pieces. The evaluation naturally favours the queen.
**Alternatives:** MCTS is a poor fit for chess at this scale. Calling Stockfish is out of scope.

### AI runs on a worker thread
The GUI starts a `threading.Thread` that searches a **copy** of the board and returns the result through a `queue.Queue`, which the main loop polls every frame. A shared `stop` flag (`threading.Event`) is set on window close or new game, and the search checks it between nodes.
**Why:** pygame must stay on the main thread, and a thread is enough because the GUI only needs to keep rendering, not run in parallel. **Alternative:** `multiprocessing` would avoid the GIL but needs a pickled board and is more complex for little gain.

### Rendering pieces with Unicode glyphs
Pieces are drawn with the Unicode chess symbols (♔♕♖♗♘♙), using a system font that has them (DejaVu Sans, which is usually available on Linux, found with `pygame.font.match_font`). If no such font is found, the fallback is letters inside circles. This avoids shipping image assets.

### GUI state machine
The window has three states: `SETUP` (colour and difficulty buttons), `PLAYING` (sub-states for the human's turn, the AI thinking and the promotion dialog open) and `GAME_OVER` (a result banner plus New Game). Undo takes back two plies when the AI has replied, or one ply if the AI has not moved yet. The window is 640×640 for the board plus a side panel of about 200 px for status, Undo and New Game.

## Risks / Trade-offs

- [Python search is slow, so Hard may feel weak] → Iterative deepening with a time cap and good move ordering. The strength target is casual, which the spec reflects with its tactical-competence scenarios.
- [The chess glyph font may be missing on some systems] → Fall back to drawing letters.
- [The GIL may cause frame stutter while the AI searches] → The search periodically sleeps for 0 s (`time.sleep(0)`) to yield, and the GUI only needs about 30 FPS.
- [Move generation has subtle bugs, such as en passant discovered checks or castling rights after a rook is captured] → Perft tests on several known positions.
- [pygame is not installed] → `uv sync` installs it from `uv.lock`, and task 1.2 adds it. Engine tests do not import pygame.

## Migration Plan

None: this is a new project with no existing users or data.
