# Tasks

## 1. Project setup

- [x] 1.1 Initialise the project with `uv init --app` (Python 3.12, `.python-version`), then create the `chess_game/` package (`__init__.py`, `gui/__init__.py`), `tests/` and a `main.py` stub. Verify that `uv run python -c "import chess_game"` succeeds.
- [x] 1.2 Add pygame with `uv add "pygame>=2.5"`. Verify that `pyproject.toml` lists it, that `uv.lock` exists, and that `uv run python -c "import pygame"` succeeds.

## 2. Board and moves

- [x] 2.1 Implement the board in `chess_game/board.py`: 64-square mailbox, piece constants, `Move` (from, to, promotion, flags) and conversion between squares and algebraic names. Verify with unit tests that `"e4"` maps to its square index and back.
- [x] 2.2 Implement FEN parsing and output, with the starting position as the default. Verify that a test round-trips the start FEN and the Kiwipete FEN unchanged.
- [x] 2.3 Implement `make_move` and `unmake_move` with undo records covering captures, castling-rights updates (including when a rook is captured on its home square), the en passant target, the halfmove clock and the fullmove number. Verify that a test shows make followed by unmake restores an identical FEN for every move in several positions.

## 3. Move generation and rules

- [x] 3.1 In `movegen.py`, implement attack detection (`is_square_attacked`) and pseudo-legal moves for all pieces, including double pawn pushes, en passant and promotions to queen, rook, bishop and knight. Verify with unit tests for each piece type.
- [x] 3.2 Implement castling generation (rights, empty path, start, transit and destination squares not attacked) and the legal-move filter (the king is not left in check). Verify with tests for castling through check, the rook-moved and rook-captured cases, and the pinned-piece scenario.
- [x] 3.3 Add perft tests in `tests/test_perft.py`. Verify the start position at depths 1–3 (20, 400, 8,902), Kiwipete at depths 1–2 (48, 2,039) and an en passant and promotion position.
- [x] 3.4 Implement `Game` in `game.py`: move history, move by UCI string or `Move`, check status, undo, and a repetition counter that uses position keys. Verify that a test showing undo restores the repetition counts passes.
- [x] 3.5 Implement `Game.result()` for checkmate, stalemate, the fifty-move rule, threefold repetition and insufficient material. Verify with tests for Fool's mate, a known stalemate FEN, a halfmove clock of 100, knight shuffles reaching threefold repetition, and K v K, K+N v K and K+B v K+B on same-coloured squares.

## 4. AI opponent

- [x] 4.1 Implement the evaluation in `ai.py` (material plus piece-square tables, with an endgame king table). Verify that a test gives the start position a score of 0 and an extra queen about +900.
- [x] 4.2 Implement negamax with alpha-beta pruning, MVV-LVA move ordering, quiescence search and mate-distance scoring. Verify that tests find mate in one and capture a free queen at Medium.
- [x] 4.3 Add difficulty levels (Easy: depth 1 with a random choice inside a margin; Medium: depth 3 and 4 s; Hard: depth 4 and 12 s), iterative deepening, a time limit and a `stop` event. Verify with tests that every AI move is legal, that a game-over position returns `None`, and that Medium returns within 5 s on a middlegame FEN.

## 5. Pygame GUI

- [x] 5.1 In `gui/render.py`, draw the board with coordinates, flip it for Black, and draw pieces with Unicode glyphs plus a letter fallback. Verify by running `uv run main.py` and checking the starting position by eye in both orientations.
- [x] 5.2 Build the setup screen in `gui/widgets.py` and `gui/app.py`, with colour (White or Black) and difficulty buttons. Verify manually that choosing Black makes the AI play first.
- [x] 5.3 Implement click-to-move: selection, legal-target highlights, reselection and illegal-click handling, and highlights for the last move and for a king in check. Verify manually that e2–e4 works and an illegal click makes no move.
- [x] 5.4 Add the promotion dialog. Verify manually, by starting from a test FEN with a pawn on the 7th rank, that choosing a rook places a rook.
- [x] 5.5 Run the AI on a worker thread with a queue, show the thinking status, and ignore input on the AI's turn. Set the stop event on close or new game. Verify manually that the window still redraws during a Hard search and closes immediately when quit mid-search.
- [x] 5.6 Add the game-over banner (result and reason), plus New Game and Undo buttons (Undo takes back a full turn). Verify manually that Fool's mate shows "Checkmate — Black wins", that Undo restores the player's turn, and that New Game returns to the setup screen.
- [x] 5.7 Write a `README.md` covering install (`uv sync`), run (`uv run main.py`), test (`uv run python -m unittest discover tests`) and controls. Verify that the documented commands run as written.

## 6. Integration check

- [x] 6.1 Run the full test suite with `uv run python -m unittest discover tests` and confirm it passes with no pygame import in the engine or AI tests. Then play one complete game against each difficulty level to verify end-to-end behaviour against `specs/chess-gui`.

## Workflow follow-up

- Optionally run verify, then archive the change once you have reviewed it.
