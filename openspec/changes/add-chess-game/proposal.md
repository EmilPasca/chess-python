# Proposal

## Why

The project is empty, and the goal is a playable chess game written in Python. One person should be able to play a full game of chess, with every official rule, against a computer opponent in a desktop window.

## What Changes

- Add a pure-Python chess engine that represents the board and generates legal moves. It covers every rule: castling, en passant, promotion, check, checkmate, stalemate, the fifty-move rule, threefold repetition and insufficient material.
- Add a computer opponent that picks moves by searching ahead (minimax with alpha-beta pruning) and has selectable difficulty levels.
- Add a pygame desktop interface. The human chooses a colour, then moves pieces by clicking. The interface highlights legal moves, the last move and a king in check, offers a promotion choice, and shows the result when the game ends. The human can start a new game or undo a move.
- Add a `main.py` entry point, a uv-managed project (`pyproject.toml` and `uv.lock`) and automated tests for the engine and the AI.

## Capabilities

### New Capabilities
- `chess-rules`: board state, legal move generation, special moves, check detection and game-ending conditions (checkmate, stalemate and the draw rules).
- `chess-ai`: the computer opponent. Covers how it chooses a legal move, the difficulty levels and how long it may take to respond.
- `chess-gui`: the pygame window. Covers board rendering, mouse input, move highlighting, the promotion dialog, game-over display, new game, undo and choosing a colour.

### Modified Capabilities
<!-- None: no specs exist yet. -->

## Impact

- New code: a `chess_game/` package with engine, AI and GUI modules, plus `main.py`.
- New dependency: `pygame` (≥ 2.5), declared in `pyproject.toml` and installed with `uv sync`. It is not installed in the current environment. Tests use the standard `unittest` module, and the engine and AI have no third-party dependencies.
- Tooling: uv manages the project, the lock file and the virtual environment. Python 3.12 is pinned in `.python-version`.
- Platform: Python 3.12. Runs on Linux and other desktop platforms that pygame supports.
- Out of scope: online or network play, two-human hot-seat play, chess clocks, PGN/FEN file import and export in the UI, opening books and external engines (UCI/Stockfish).
