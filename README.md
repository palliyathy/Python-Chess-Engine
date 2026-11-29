# Python-Chess-Engine

I built a full chess engine from scratch using Python. It started with a basic random AI and evolved into a strategic Minimax engine that reads official tournament opening books.

## Project Structure

* **chess.py**: The main Pygame file. This handles the visual board, piece movement, and the scrolling move history interface.
* **engine.py**: The rulebook. It handles move generation, check and checkmate detection, castling rights, and en passant rules.
* **ai.py**: The AI opponent. It runs a Minimax algorithm with Alpha-Beta Pruning to think multiple moves ahead quickly. It also scores board positions using Piece-Square Tables and Tactical Move Ordering (MVV-LVA) to prioritize smart piece development.
* **book.py**: The opening book integration. It generates a unique 64-bit Zobrist Hash of the current board state and uses it to look up standard opening moves in a PolyGlot `.bin` file.

## Features

* Full implementation of standard chess rules including castling, en passant, and pawn promotion.
* Pygame interface with legal move highlighting and algebraic notation logging.
* Optimized AI decision making using Alpha-Beta Pruning to prevent performance bottlenecks.
* Custom Zobrist Hashing algorithm mapped to official PolyGlot keys for perfect early-game moves.

## How to Run

Make sure you have Python and Pygame installed, then run `chess.py` to start the game. You can configure the human player color or disable the AI entirely in the settings variables.