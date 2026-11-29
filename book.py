# Author: Yuvraj Palliyath
# Date: July 5, 2026

import random
import struct
import os
import settings
import polyglot_keys
import engine

# IMPORTANT: Polyglot does NOT lay these out as "all white then all black".
# It alternates black/white for each piece type. Getting this wrong means
# every hash you compute will silently never match anything in a .bin book.
PIECE_OFFSETS = {
    "bP": 0, "wP": 1,
    "bN": 2, "wN": 3,
    "bB": 4, "wB": 5,
    "bR": 6, "wR": 7,
    "bQ": 8, "wQ": 9,
    "bK": 10, "wK": 11
}

ENTRY_SIZE = 16
ENTRY_FORMAT = ">QHHI"  # key (u64), move (u16), weight (u16), learn (u32) - all big-endian

PROMOTION_PIECES = {0: None, 1: "N", 2: "B", 3: "R", 4: "Q"}

class OpeningBook():
    def __init__(self, book_path=None):
        self.polyglot_keys = polyglot_keys.KEYS
        self.entries = []  # list of (key, move, weight), sorted by key
        if book_path:
            self.load_book(book_path)

    def load_book(self, filepath):
        self.entries = []
        if not os.path.exists(filepath):
            print(f"Warning: opening book not found at '{filepath}'. Playing without a book.")
            return

        with open(filepath, "rb") as f:
            data = f.read()

        if len(data) % ENTRY_SIZE != 0:
            print("Warning: book file size isn't a multiple of 16 bytes - file may be corrupt.")

        num_entries = len(data) // ENTRY_SIZE
        for i in range(num_entries):
            chunk = data[i * ENTRY_SIZE:(i + 1) * ENTRY_SIZE]
            key, move, weight, _learn = struct.unpack(ENTRY_FORMAT, chunk)
            self.entries.append((key, move, weight))
        # .bin books are already sorted ascending by key, which _find_entries relies on.

    def get_zobrist_hash(self, board):
        zobrist_hash = 0
        for r in range(settings.BOARD_SIZE):
            for c in range(settings.BOARD_SIZE):
                if board[r][c] != "--":
                    piece = board[r][c]
                    polyglot_square = (7 - r) * 8 + c
                    offset = PIECE_OFFSETS[piece]
                    key_index = offset * 64 + polyglot_square
                    zobrist_hash ^= self.polyglot_keys[key_index]
        if engine.white_to_move:
            zobrist_hash ^= self.polyglot_keys[780]
        
        if engine.castling_rights["wks"]:
            zobrist_hash ^= self.polyglot_keys[768]
        if engine.castling_rights["wqs"]:
            zobrist_hash ^= self.polyglot_keys[769]
        if engine.castling_rights["bks"]:
            zobrist_hash ^= self.polyglot_keys[770]
        if engine.castling_rights["bqs"]:
            zobrist_hash ^= self.polyglot_keys[771]

        #if engine.en_passant_possible is not None:
        #    row, col = engine.en_passant_possible
        #    zobrist_hash ^= self.polyglot_keys[col + 772]

        return zobrist_hash

    def _find_entries(self, key):
        """Binary search self.entries (sorted by key) for all entries matching key."""
        lo, hi = 0, len(self.entries)
        while lo < hi:
            mid = (lo + hi) // 2
            if self.entries[mid][0] < key:
                lo = mid + 1
            else:
                hi = mid

        matches = []
        i = lo
        while i < len(self.entries) and self.entries[i][0] == key:
            matches.append(self.entries[i])
            i += 1
        return matches

    def decode_move(self, move_int, board):
        """
        Decode a Polyglot 16-bit move into ((start_row, start_col), (end_row, end_col), promotion).

        Polyglot bit layout (from LSB):
          bits 0-2:  to file
          bits 3-5:  to rank   (0 = rank 1)
          bits 6-8:  from file
          bits 9-11: from rank (0 = rank 1)
          bits 12-14: promotion piece (0=none, 1=N, 2=B, 3=R, 4=Q)
        """
        to_square = move_int & 0x3F
        from_square = (move_int >> 6) & 0x3F
        promotion_bits = (move_int >> 12) & 0x7

        from_rank, from_file = divmod(from_square, 8)
        to_rank, to_file = divmod(to_square, 8)

        # Polyglot rank 0 = rank 1 = our board row 7. So board_row = 7 - polyglot_rank.
        start_row, start_col = 7 - from_rank, from_file
        end_row, end_col = 7 - to_rank, to_file

        promotion = PROMOTION_PIECES.get(promotion_bits)

        # Polyglot encodes castling as the king "capturing" its own rook
        # (e.g. e1h1 for White kingside), NOT as a normal 2-square king move.
        # Translate that into the king-moves-2-squares format this engine uses.
        moving_piece = board[start_row][start_col]
        if moving_piece != "--" and moving_piece[1] == "K" and start_row == end_row and abs(start_col - end_col) > 1:
            if end_col > start_col:
                end_col = 6  # Kingside
            else:
                end_col = 2  # Queenside

        return (start_row, start_col), (end_row, end_col), promotion

    def get_book_move(self, board):
        """
        Look up the current position in the book. Returns ((start_row, start_col),
        (end_row, end_col), promotion) chosen by weighted random among matching
        entries, or None if the book has no entry (or isn't loaded) for this position.
        """
        if not self.entries:
            return None

        key = self.get_zobrist_hash(board)
        matches = self._find_entries(key)
        if not matches:
            return None

        total_weight = sum(weight for _key, _move, weight in matches)
        if total_weight <= 0:
            chosen = random.choice(matches)
        else:
            pick = random.randint(1, total_weight)
            running = 0
            chosen = matches[-1]
            for entry in matches:
                running += entry[2]
                if pick <= running:
                    chosen = entry
                    break

        _key, move_int, _weight = chosen
        return self.decode_move(move_int, board)