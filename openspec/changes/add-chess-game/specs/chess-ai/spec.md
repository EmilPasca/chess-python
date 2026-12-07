# Spec Delta

## Purpose

Defines the computer opponent: how it chooses moves, how strong it plays at each difficulty level, and how fast it must respond.

## ADDED Requirements

### Requirement: AI plays only legal moves
On its turn the computer opponent SHALL choose exactly one move from the current position's legal moves. When the game is over, it SHALL return no move.

#### Scenario: AI move is legal
- **WHEN** the AI is asked for a move in any position that is not game over
- **THEN** the returned move is one of that position's legal moves

#### Scenario: No move when game is over
- **WHEN** the AI is asked for a move in a checkmate or stalemate position
- **THEN** it returns no move

### Requirement: Difficulty levels
The AI SHALL offer three difficulty levels: Easy, Medium and Hard. Each higher level SHALL search at least as deep as the level below it.

#### Scenario: Selecting difficulty
- **WHEN** the player selects Hard
- **THEN** the AI searches deeper than it does at Easy

### Requirement: Tactical competence
At Medium and Hard, the AI SHALL play a checkmate in one when one is available, and SHALL capture a piece left undefended rather than ignore it.

#### Scenario: Finds mate in one
- **GIVEN** a position where the AI to move has a checkmate in one move
- **WHEN** the AI at Medium is asked for a move
- **THEN** it plays the checkmating move

#### Scenario: Takes free queen
- **GIVEN** an undefended enemy queen that the AI can capture safely
- **WHEN** the AI at Medium is asked for a move
- **THEN** it captures the queen

### Requirement: Response time
The AI SHALL choose a move within 5 seconds at Easy and Medium, and within 15 seconds at Hard, in typical middlegame positions on an ordinary desktop computer.

#### Scenario: Medium responds promptly
- **WHEN** the AI at Medium is asked for a move in a middlegame position
- **THEN** it returns a move within 5 seconds

### Requirement: AI promotion choice
When the AI promotes a pawn, it SHALL choose which piece to promote to.

#### Scenario: AI promotes
- **WHEN** the AI's best move is a pawn reaching the last rank
- **THEN** the move includes the promotion piece, normally a queen
