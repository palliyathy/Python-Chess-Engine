# Author: Yuvraj Palliyath
# Date: July 5, 2026

import settings

board = [
    ["bR", "bN", "bB", "bQ", "bK", "bB", "bN", "bR"],
    ["bP", "bP", "bP", "bP", "bP", "bP", "bP", "bP"],
    ["--", "--", "--", "--", "--", "--", "--", "--"],
    ["--", "--", "--", "--", "--", "--", "--", "--"],
    ["--", "--", "--", "--", "--", "--", "--", "--"],
    ["--", "--", "--", "--", "--", "--", "--", "--"],
    ["wP", "wP", "wP", "wP", "wP", "wP", "wP", "wP"],
    ["wR", "wN", "wB", "wQ", "wK", "wB", "wN", "wR"]
]

# Chess Notation Mapping
cols_to_files = {0: 'a', 1: 'b', 2: 'c', 3: 'd', 4: 'e', 5: 'f', 6: 'g', 7: 'h'}
rows_to_ranks = {0: '8', 1: '7', 2: '6', 3: '5', 4: '4', 5: '3', 6: '2', 7: '1'}

white_to_move = True
white_king_location = (7, 4)
black_king_location = (0, 4)
en_passant_possible = None
move_log = []
last_move = None
board_history = []

castling_rights = {
    "wks": True, "wqs" : True,
    "bks": True, "bqs": True
}

def get_sliding_moves(row, col, color, board, directions):
    moves = []
    for d in directions:
        for i in range(1, 8):
            r = row + (d[0] * i)
            c = col + (d[1] * i)

            if 0 <= r < settings.BOARD_SIZE and 0 <= c < settings.BOARD_SIZE:
                target_square = board[r][c]

                if target_square == "--": # If empty square, keep sliding
                    moves.append((r, c))
                elif target_square[0] != color: # If enemy square, capture, then stop
                    moves.append((r, c))
                    break
                else: # If friendly, stop
                    break
            else:
                break
    return moves

def get_possible_moves(piece, row, col, board, is_attack_check=False):
    moves = []
    color = piece[0]
    piece_type = piece[1]

    # PAWN RULES
    if piece_type == "P":
        if color == "w":
            direction = -1
            start_row = 6
            enemy_color = "b"
        else:
            direction = 1
            start_row = 1
            enemy_color = "w"


        if 0 <= row + direction < settings.BOARD_SIZE and board[row + direction][col] == "--":
            moves.append((row + direction, col))
            
            # Moving forward two
            if row == start_row and board[row + (direction * 2)][col] == "--":
                moves.append((row + (direction * 2), col))

        # Capture Diagonally Left
        if 0 <= row + direction < settings.BOARD_SIZE and col - 1 >= 0:
            target_square = board[row + direction][col - 1]
            if target_square != "--" and target_square[0] == enemy_color:
                moves.append((row + direction, col - 1))

        # Capture Diagonally Right
        if 0 <= row + direction < settings.BOARD_SIZE and col + 1 < settings.BOARD_SIZE:
            target_square = board[row + direction][col + 1]
            if target_square != "--" and target_square[0] == enemy_color:
                moves.append((row + direction, col + 1))

        # En Passant Capture Options
        if en_passant_possible is not None:
            if (color == "w" and row == 3) or (color == "b" and row == 4):
                # If ghost square is diagonally left:
                if en_passant_possible == (row + direction, col - 1):
                    moves.append((row + direction, col - 1))
                # If the ghost square is diagonally right
                elif en_passant_possible == (row + direction, col + 1):
                    moves.append((row + direction, col + 1))
    
    # KNIGHT RULES
    elif piece_type == "N":
        knight_jumps = [
            (-2, -1), (-2, 1), # Up 2, Left/Right 1
            (-1, -2), (-1, 2), # Up 1, Left/Right 2
            (1, -2), (1, 2), # Down 1, Left/Right 2
            (2, -1), (2, 1) # Down 2, Left/Right 1
        ]

        for jump in knight_jumps:
            r = row + jump[0]
            c = col + jump[1]

            if 0 <= r < settings.BOARD_SIZE and 0 <= c < settings.BOARD_SIZE:
                target_square = board[r][c]
                if target_square == "--" or target_square[0] != color:
                    moves.append((r, c))

    # SLIDING PIECE RULES (Rook, Bishop, Queen)
    elif piece_type in ("R", "B", "Q"):
        rook_directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]
        bishop_directions = [(-1, -1), (-1, 1), (1, -1), (1, 1)]

        if piece_type == "R":
            directions = rook_directions
        elif piece_type == "B":
            directions = bishop_directions
        else:
            # Queen is just rook and bishop combined
            directions = rook_directions + bishop_directions 
       
        moves.extend(get_sliding_moves(row, col, color, board, directions))

    # KING RULES
    elif piece_type == "K":
        king_moves = [
            (-1, -1), (-1, 0), (-1, 1),
            (0, -1),           (0, 1),
            (1, -1),  (1, 0),  (1, 1)
        ]

        for move in king_moves:
            r = row + move[0]
            c = col + move[1]

            if 0 <= r < settings.BOARD_SIZE and 0 <= c < settings.BOARD_SIZE:
                target_square = board[r][c]

                if target_square == "--" or target_square[0] != color:
                    moves.append((r, c))

        if not is_attack_check:
            # Castling Checklist
            if color == "w":
                enemy_color = "b"
            else:
                enemy_color = "w"

            # Safety net: only even consider castling if this king is still on its
            # actual home square. Without this, a stale castling_rights flag like if
            # some code path forgets to clear it after the king/rook has moved would
            # let a king that has wandered elsewhere "castle" to the hardcoded g1/c1/
            # g8/c8 square - i.e. teleport there from wherever it actually is.
            home_row = 7 if color == "w" else 0
            is_on_home_square = (row == home_row and col == 4)

            # Rule 1. The King can't currently be in check
            if is_on_home_square and not square_under_attack(row, col, enemy_color, board):
                if color == "w":
                    # White Kingside Castle
                    if castling_rights["wks"] and board[7][5] == "--" and board[7][6] == "--":
                        if not square_under_attack(7, 5, enemy_color, board):
                            moves.append((7, 6))
                    # White Queenside Castle
                    if castling_rights["wqs"] and board[7][3] == "--" and board[7][2] == "--" and board[7][1] == "--":
                        if not square_under_attack(7, 3, enemy_color, board):
                            moves.append((7, 2))

                else:
                    # Black Kingside Castle
                    if castling_rights["bks"] and board[0][5] == "--" and board[0][6] == "--":
                        if not square_under_attack(0, 5, enemy_color, board):
                            moves.append((0, 6))
                    # Black Queenside Castle
                    if castling_rights["bqs"] and board[0][3] == "--" and board[0][2] == "--" and board[0][1] == "--":
                        if not square_under_attack(0, 3, enemy_color, board):
                            moves.append((0, 2))

    return moves

def square_under_attack(target_row, target_col, enemy_color, board):
    # Scan all squares on the board
    for r in range(settings.BOARD_SIZE):
        for c in range(settings.BOARD_SIZE):
            piece = board[r][c]

            if piece != "--" and piece[0] == enemy_color:
                # Get all the squares this enemy piece can hit
                enemy_moves = get_possible_moves(piece, r, c, board, is_attack_check=True)

                # If the target square is in the line of fire, the radar pings True
                if (target_row, target_col) in enemy_moves:
                    return True
    # If every enemy piece can't hit the square, it's safe
    return False

def get_valid_moves(piece, row, col, board):
    possible_moves = get_possible_moves(piece, row, col, board)
    safe_valid_moves = []
    color = piece[0]
    if color == "w":
        enemy_color = "b"
    else:
        enemy_color = "w"

    for move in possible_moves:
        move_row, move_col = move

        # SIMULATE THE MOVE
        # Save whatever was on the target square in case it was a capture
        captured_piece = board[move_row][move_col]

        # Temporarily move the piece on the 2D list
        board[move_row][move_col] = piece
        board[row][col] = "--"

        # If the piece moving is the King, its simulated new spot needs to be tracked
        if piece[1] == "K":
            king_r, king_c = move_row, move_col
        else:
            # Otherwise, just check its normal tracking location
            if color == "w":
                king_r, king_c = white_king_location
            else:
                king_r, king_c = black_king_location

        # If the King isn't under attack in the simulated reality, the move is legal
        if not square_under_attack(king_r, king_c, enemy_color, board):
            safe_valid_moves.append(move)

        # Undo the move
        board[row][col] = piece
        board[move_row][move_col] = captured_piece
    
    return safe_valid_moves

def check_game_over(board, white_to_move):
    if check_insufficient_material(board):
        return True, "Draw! Insufficient Material"
    
    # Create a photograph string of the exact current game state
    current_state = str(board) + str(white_to_move) + str(castling_rights) + str(en_passant_possible)
    if board_history.count(current_state) >= 3:
        return True, "Draw! Three-Fold Repetition"

    if white_to_move:
        current_color = "w"
    else:
        current_color = "b"

    for r in range(settings.BOARD_SIZE):
        for c in range(settings.BOARD_SIZE):
            piece = board[r][c]

            if piece != "--" and piece[0] == current_color:
                if len(get_valid_moves(piece, r, c, board)) > 0:
                    return False, ""
                
    # If we reach here, the player has zero valid moves
    if current_color == "w":
        king_r, king_c = white_king_location
        enemy_color = "b"
    else:
        king_r, king_c = black_king_location
        enemy_color = "w"

    if square_under_attack(king_r, king_c, enemy_color, board):
        if current_color == "w":
            winner = "Black"
        else:
            winner = "White"
        return True, f"Checkmate! {winner} wins!"
    else:
        return True, "Stalemate! It's a draw."
    
def get_chess_notation(piece, start_col, end_row, end_col, captured_piece, is_castling=False, promotion_choice=None):
    # 1. Handle Castling
    if is_castling:
        # If the King moved right, it's Kingside (O-O). Otherwise, Queenside (O-O-O).
        if end_col > start_col:
            return "O-O"
        else:
            return "O-O-O"

    piece_type = piece[1] 
    end_square = cols_to_files[end_col] + rows_to_ranks[end_row]
    is_capture = captured_piece != "--"
    
    # 2. Handle Normal Moves and Captures
    if piece_type == 'P':
        if is_capture:
            notation = f"{cols_to_files[start_col]}x{end_square}"
        else:
            notation = end_square
    else:
        if is_capture:
            notation = f"{piece_type}x{end_square}"
        else:
            notation = f"{piece_type}{end_square}"
            
    # 3. Handle Promotions
    if promotion_choice:
        notation += f"={promotion_choice}"
        
    return notation

def check_insufficient_material(board):
    pieces = []
    for r in range(settings.BOARD_SIZE):
        for c in range(settings.BOARD_SIZE):
            if board[r][c] != "--":
                pieces.append(board[r][c])
    
    # 1. King vs King
    if len(pieces) == 2: 
        return True
    
    # 2. King + Minor Piece vs King
    if len(pieces) == 3:
        for p in pieces:
            if p[1] == "N" or p[1] == "B":
                return True
                
    return False

def update_castling_rights(moved_piece, old_row, old_col):
    """
    Call this after ANY move (human or AI) that actually moves moved_piece
    from (old_row, old_col). Keeping this in one place means both move
    paths always agree on when a king/rook has forfeited castling rights,
    instead of silently drifting out of sync.
    """
    if moved_piece == "wK":
        castling_rights["wks"] = False
        castling_rights["wqs"] = False
    elif moved_piece == "bK":
        castling_rights["bks"] = False
        castling_rights["bqs"] = False
    elif moved_piece == "wR":
        if old_row == 7 and old_col == 7:
            castling_rights["wks"] = False
        elif old_row == 7 and old_col == 0:
            castling_rights["wqs"] = False
    elif moved_piece == "bR":
        if old_row == 0 and old_col == 7:
            castling_rights["bks"] = False
        elif old_row == 0 and old_col == 0:
            castling_rights["bqs"] = False

def get_all_valid_moves(board, color):
    all_moves = []
    for r in range(settings.BOARD_SIZE):
        for c in range(settings.BOARD_SIZE):
            piece = board[r][c]
            if piece != "--" and piece[0] == color:
                piece_valid_moves = get_valid_moves(piece, r, c, board)
                for move in piece_valid_moves:
                    all_moves.append(((r, c), move))
    return all_moves