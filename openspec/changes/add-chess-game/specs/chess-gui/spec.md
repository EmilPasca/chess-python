# Spec Delta

## Purpose

Defines the desktop window a human uses to play chess against the computer: what it shows and how the player interacts with it.

## ADDED Requirements

### Requirement: Game setup screen
Before a game starts, the window SHALL let the player choose to play as White or Black and pick the AI difficulty (Easy, Medium or Hard).

#### Scenario: Playing as Black
- **WHEN** the player chooses Black and starts the game
- **THEN** the board is drawn with Black's pieces at the bottom and the AI makes White's first move

### Requirement: Board display
The window SHALL draw an 8×8 board with alternating square colours, every piece in its current position, and rank and file labels. White SHALL be at the bottom unless the player plays Black.

#### Scenario: Initial board
- **WHEN** a game starts with the player as White
- **THEN** all 32 pieces appear in their starting squares with White at the bottom

### Requirement: Click-to-move input
The player SHALL move by clicking one of their own pieces and then a destination square. After the first click, the window SHALL highlight the selected piece and all of its legal destinations.

#### Scenario: Select and move
- **WHEN** the player clicks their pawn on e2 and then clicks e4
- **THEN** the pawn moves to e4 and the turn passes to the AI

#### Scenario: Illegal destination ignored
- **WHEN** the player selects a piece and clicks a square that is not a legal destination
- **THEN** no move is made. If the square holds another of the player's pieces, that piece becomes selected instead; otherwise the selection is cleared.

#### Scenario: Input blocked on AI turn
- **WHEN** the player clicks the board while the AI is thinking
- **THEN** the click has no effect

### Requirement: Visual feedback
The window SHALL highlight the from and to squares of the last move, highlight a king that is in check, and show whose turn it is or that the AI is thinking.

#### Scenario: Check highlight
- **WHEN** a move puts a king in check
- **THEN** that king's square is highlighted

### Requirement: Promotion dialog
When the player moves a pawn to the last rank, the window SHALL ask them to choose a queen, rook, bishop or knight before the move is completed.

#### Scenario: Choosing promotion
- **WHEN** the player moves a pawn to the last rank and picks the rook in the dialog
- **THEN** a rook of the player's colour appears on that square

### Requirement: Responsive window while AI thinks
The window SHALL keep drawing and responding to close requests while the AI is computing its move.

#### Scenario: Close during AI search
- **WHEN** the player closes the window while the AI is thinking
- **THEN** the application exits promptly

### Requirement: Game over display
When the game ends, the window SHALL show the result and its reason (for example "Checkmate — White wins" or "Draw by threefold repetition") and SHALL stop accepting moves.

#### Scenario: Checkmate shown
- **WHEN** the AI checkmates the player
- **THEN** a message names the winner and the reason "checkmate", and clicks on the board no longer move pieces

### Requirement: New game and undo
The player SHALL be able to start a new game at any time, and to undo their last move together with the AI's reply.

#### Scenario: Undo a full turn
- **WHEN** the player presses undo after the AI has replied
- **THEN** both the AI's reply and the player's last move are taken back, and it is the player's turn again

#### Scenario: New game
- **WHEN** the player chooses new game
- **THEN** the setup screen is shown and the old game is discarded
