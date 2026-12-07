# Chess

Play chess against the computer in a desktop window. The game is written in Python, uses pygame for the window, and enforces every rule of chess:

- castling, en passant and promotion
- check, checkmate and stalemate
- draws by the fifty-move rule, threefold repetition and insufficient material

## Requirements

- [uv](https://docs.astral.sh/uv/). It installs Python 3.12 and pygame for you.
- A desktop session to open the game window in.

## Install

```sh
uv sync
```

## Run

```sh
uv run main.py
```

To start from a custom position (useful for testing), set a FEN string:

```sh
CHESS_START_FEN="4k3/P7/8/8/8/8/8/4K3 w - - 0 1" uv run main.py
```

## Controls

| Action | How |
|---|---|
| Choose colour and difficulty | Click **White** or **Black**, then **Easy**, **Medium** or **Hard**, then **Start game** |
| Move a piece | Click one of your pieces, then a highlighted square. Dots mark empty squares and rings mark captures. |
| Change or clear the selection | Click another of your pieces, or any other square. **Esc** also clears it. |
| Promote a pawn | Move it to the last rank, then pick the piece in the dialog |
| Undo | **Undo** button or **U**. It takes back your last move and the computer's reply. |
| New game | **New game** button or **N**. It returns to the setup screen. |

If you play Black, the board is flipped and the computer moves first. The last move is highlighted, and a king in check gets a red glow. When the game ends, the result and its reason appear over the board.

The computer has three difficulty levels:

| Level | Search depth | Time limit |
|---|---|---|
| Easy | 1 move ahead | Picks randomly among moves that are nearly the best |
| Medium | 3 plies | 4 s |
| Hard | 4 plies | 12 s |

## Tests

```sh
uv run python -m unittest discover tests
```

- The engine and AI tests do not import pygame.
- The GUI tests run headless, using SDL's dummy video driver.
- Move generation is checked against standard perft node counts.

## Layout

```
main.py              entry point
chess_game/
  board.py           board, moves, FEN, make/unmake
  movegen.py         attack detection and legal move generation
  game.py            game state, undo, game-ending rules
  ai.py              evaluation and alpha-beta search
  gui/               pygame window: app, rendering and widgets
tests/               unittest suite
```
