# Spec Delta

## Purpose

Defines the rules of standard chess as the game enforces them: the board state, which moves are legal, special moves, check, and how a game ends.

## ADDED Requirements

### Requirement: Standard starting position
A new game SHALL begin from the standard chess starting position. White moves first, both sides have every castling right, no en passant target exists, and the halfmove clock is 0.

#### Scenario: New game setup
- **WHEN** a new game is started
- **THEN** the board matches the FEN `rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1`

#### Scenario: Twenty opening moves
- **WHEN** legal moves are requested in the starting position
- **THEN** exactly 20 moves are returned

### Requirement: Legal move generation
The game SHALL accept only legal moves: moves that follow the piece's movement rules and do not leave the mover's own king in check. Any other move SHALL be rejected and the position left unchanged.

#### Scenario: Illegal move rejected
- **WHEN** White tries to move a pawn from e2 to e5 in the starting position
- **THEN** the move is rejected and the position does not change

#### Scenario: Pinned piece cannot expose king
- **GIVEN** a white bishop on e2 pinned by a black rook on e8 against the white king on e1
- **WHEN** legal moves are requested for the bishop
- **THEN** no moves are returned

#### Scenario: Move generation correctness
- **WHEN** legal moves are counted to depth 3 from the starting position
- **THEN** the count is 8,902 (the standard perft value)

### Requirement: Castling
A king SHALL be able to castle kingside or queenside only if neither the king nor that rook has moved, the squares between them are empty, the king is not in check, and the king does not pass through or land on an attacked square.

#### Scenario: Kingside castling
- **GIVEN** White has kingside castling rights and f1 and g1 are empty and not attacked
- **WHEN** White moves the king from e1 to g1
- **THEN** the king ends on g1, the rook from h1 ends on f1, and White loses both castling rights

#### Scenario: Castling through check refused
- **GIVEN** a black piece attacks f1
- **WHEN** White tries to castle kingside
- **THEN** the move is rejected

#### Scenario: Rook move removes the right
- **WHEN** the h1 rook moves
- **THEN** White can no longer castle kingside

### Requirement: En passant
A pawn SHALL be able to capture en passant only on the move right after an enemy pawn advances two squares and lands beside it.

#### Scenario: En passant capture
- **GIVEN** a white pawn on e5 and a black pawn that just moved from d7 to d5
- **WHEN** White moves the pawn from e5 to d6
- **THEN** the black pawn on d5 is removed

#### Scenario: Right expires
- **GIVEN** an en passant capture was available but White played a different move
- **WHEN** it is White's turn again
- **THEN** that en passant capture is not legal

### Requirement: Pawn promotion
A pawn that reaches the last rank SHALL be promoted to a queen, rook, bishop or knight of the player's choice.

#### Scenario: Promotion to knight
- **WHEN** a white pawn moves from a7 to a8 and the player chooses a knight
- **THEN** a white knight stands on a8 and no pawn remains there

### Requirement: Check detection
The game SHALL report when the side to move is in check.

#### Scenario: King in check
- **GIVEN** a position where a black rook attacks the white king and it is White's move
- **WHEN** the game state is queried
- **THEN** White is reported as in check

### Requirement: Checkmate and stalemate
The game SHALL end as soon as the side to move has no legal moves. It is checkmate, a win for the other side, if that side is in check, and a draw by stalemate if it is not.

#### Scenario: Fool's mate
- **WHEN** the moves f3, e5, g4, Qh4 are played from the starting position
- **THEN** the game ends with Black winning by checkmate

#### Scenario: Stalemate
- **GIVEN** the side to move is not in check and has no legal moves
- **WHEN** the game state is queried
- **THEN** the game is over as a draw by stalemate

### Requirement: Draw rules
The game SHALL end in a draw by the fifty-move rule after 100 consecutive halfmoves without a capture or a pawn move, by threefold repetition when the same position (pieces, side to move, castling rights and en passant possibility) occurs three times, and by insufficient material.

#### Scenario: Fifty-move rule
- **WHEN** 100 halfmoves in a row are played with no capture and no pawn move
- **THEN** the game ends as a draw by the fifty-move rule

#### Scenario: Threefold repetition
- **WHEN** both sides move their knights out and back twice, so the starting position occurs for the third time
- **THEN** the game ends as a draw by threefold repetition

#### Scenario: Insufficient material
- **WHEN** only the two kings remain, or kings plus a single bishop or knight
- **THEN** the game ends as a draw by insufficient material

### Requirement: Undo
The game SHALL be able to take back the most recent move and restore the exact earlier state, including castling rights, the en passant target, the clocks and the repetition history.

#### Scenario: Undo restores state
- **WHEN** a move is made and then undone
- **THEN** the position is identical to the one before the move
