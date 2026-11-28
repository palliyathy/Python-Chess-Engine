import random
import settings
import engine

def find_random_move(valid_moves):
    if len(valid_moves) == 0:
        return None
    return random.choice(valid_moves)

PIECES_VALUES = {
    "P": 1,
    "N": 3,
    "B": 3,
    "R": 5,
    "Q": 9,
    "K": 10000
}

PAWN_TABLE = [
    [ 0.0,  0.0,  0.0,  0.0,  0.0,  0.0,  0.0,  0.0],  # 8th rank (handled by promotion logic usually)
    [ 0.5,  0.5,  0.5,  0.5,  0.5,  0.5,  0.5,  0.5],  # 7th rank - Close to promoting!
    [ 0.1,  0.1,  0.2,  0.3,  0.3,  0.2,  0.1,  0.1],  # 6th rank - Pushing into enemy territory
    [ 0.0,  0.0,  0.1,  0.25, 0.25, 0.1,  0.0,  0.0],  # 5th rank - Cramping the opponent
    [ 0.0,  0.0,  0.0,  0.2,  0.2,  0.0,  0.0,  0.0],  # 4th rank - Central control
    [ 0.05, -0.05,-0.1,  0.0,  0.0, -0.1, -0.05, 0.05], # 3th rank
    [ 0.05,  0.1,  0.1, -0.2, -0.2,  0.1,  0.1,  0.05], # 2nd rank - Encourages d- and e-pawns to move
    [ 0.0,  0.0,  0.0,  0.0,  0.0,  0.0,  0.0,  0.0]   # 1st rank
]

KNIGHT_TABLE = [
    [-0.5, -0.4, -0.3, -0.3, -0.3, -0.3, -0.4, -0.5],
    [-0.4, -0.2,  0.0,  0.0,  0.0,  0.0, -0.2, -0.4],
    [-0.3,  0.0,  0.1,  0.15, 0.15, 0.1,  0.0, -0.3],
    [-0.3,  0.05, 0.15, 0.2,  0.2,  0.15, 0.05, -0.3],
    [-0.3,  0.0,  0.15, 0.2,  0.2,  0.15, 0.0, -0.3],
    [-0.3,  0.05, 0.1,  0.15, 0.15, 0.1,  0.05, -0.3],
    [-0.4, -0.2,  0.0,  0.0,  0.0,  0.0, -0.2, -0.4],
    [-0.5, -0.4, -0.3, -0.3, -0.3, -0.3, -0.4, -0.5]
]

BISHOP_TABLE = [
    [-0.2, -0.1, -0.1, -0.1, -0.1, -0.1, -0.1, -0.2],
    [-0.1,  0.0,  0.0,  0.0,  0.0,  0.0,  0.0, -0.1],
    [-0.1,  0.0,  0.05, 0.1,  0.1,  0.05,  0.0, -0.1],
    [-0.1,  0.05, 0.05, 0.1,  0.1,  0.05,  0.05, -0.1],
    [-0.1,  0.0,  0.1,  0.1,  0.1,  0.1,  0.0, -0.1],
    [-0.1,  0.1,  0.1,  0.1,  0.1,  0.1,  0.1, -0.1],
    [-0.1,  0.05,  0.0,  0.0,  0.0,  0.0,  0.05, -0.1],
    [-0.2, -0.1, -0.1, -0.1, -0.1, -0.1, -0.1, -0.2]
]

KING_TABLE = [
    [-0.3, -0.4, -0.4, -0.5, -0.5, -0.4, -0.4, -0.3],
    [-0.3, -0.4, -0.4, -0.5, -0.5, -0.4, -0.4, -0.3],
    [-0.3, -0.4, -0.4, -0.5, -0.5, -0.4, -0.4, -0.3],
    [-0.3, -0.4, -0.4, -0.5, -0.5, -0.4, -0.4, -0.3],
    [-0.2, -0.3, -0.3, -0.4, -0.4, -0.3, -0.3, -0.2],
    [-0.1, -0.2, -0.2, -0.2, -0.2, -0.2, -0.2, -0.1],
    [ 0.2,  0.2,  0.0,  0.0,  0.0,  0.0,  0.2,  0.2],
    [ 0.2,  0.3,  0.1,  0.0,  0.0,  0.1,  0.3,  0.2]  # <--- Look at the 0.3 bonuses on b1, c1 and g1!
]

ROOK_TABLE = [
    [ 0.0,  0.0,  0.0,  0.0,  0.0,  0.0,  0.0,  0.0],
    [ 0.5,  1.0,  1.0,  1.0,  1.0,  1.0,  1.0,  0.5], # 7th rank bonus! Rooks love it here.
    [-0.5,  0.0,  0.0,  0.0,  0.0,  0.0,  0.0, -0.5],
    [-0.5,  0.0,  0.0,  0.0,  0.0,  0.0,  0.0, -0.5],
    [-0.5,  0.0,  0.0,  0.0,  0.0,  0.0,  0.0, -0.5],
    [-0.5,  0.0,  0.0,  0.0,  0.0,  0.0,  0.0, -0.5],
    [-0.5,  0.0,  0.0,  0.0,  0.0,  0.0,  0.0, -0.5],
    [ 0.0,  0.0,  0.0,  0.5,  0.5,  0.0,  0.0,  0.0]  # Rewards moving to the d and e files
]

PSTs = {
    "P" : PAWN_TABLE,
    "N": KNIGHT_TABLE,
    "B": BISHOP_TABLE,
    "R": ROOK_TABLE,
    "K": KING_TABLE
}

def evaluate_board(board):
    total_eval = 0
    for r in range(settings.BOARD_SIZE):
        for c in range(settings.BOARD_SIZE):
            piece = board[r][c]
            if piece[0] == "w":
                total_eval += PIECES_VALUES[piece[1]]
                if piece[1] in PSTs:
                    total_eval += PSTs[piece[1]][r][c]

            elif piece[0] == "b":
                total_eval -= PIECES_VALUES[piece[1]]
                if piece[1] in PSTs:
                    total_eval -= PSTs[piece[1]][7 - r][c]
    return total_eval

# UPGRADED: Added alpha and beta to the arguments
def minimax(board, depth, alpha, beta, is_maximizing):
    if depth == 0:
        return evaluate_board(board)
    
    if is_maximizing:
        max_eval = -float("inf")
        valid_moves = engine.get_all_valid_moves(board, "w")
        valid_moves = order_moves(board, valid_moves)
        for move in valid_moves:
            start_coord, end_coord = move
            start_row, start_col = start_coord
            end_row, end_col = end_coord
            captured_piece = board[end_row][end_col]
            moved_piece = board[start_row][start_col]

            board[end_row][end_col] = moved_piece
            board[start_row][start_col] = "--"

            is_castling = moved_piece[1] == 'K' and abs(start_col - end_col) == 2

            # 2. Handle Promotions and Castling
            if moved_piece[1] == "P" and (end_row == 0 or end_row == 7):
                board[end_row][end_col] = moved_piece[0] + "Q"
            if is_castling:
                if end_col == 6: # Kingside
                    board[end_row][5] = board[end_row][7]
                    board[end_row][7] = "--"
                else: # Queenside
                    board[end_row][3] = board[end_row][0]
                    board[end_row][0] = "--"

            # Pass alpha and beta down to the next level
            evaluation = minimax(board, depth - 1, alpha, beta, False)
            
            # 3. Undo the move safely
            board[start_row][start_col] = moved_piece
            board[end_row][end_col] = captured_piece
            
            # 4. Undo the Rook if we simulated a castle!
            if is_castling:
                if end_col == 6: # Kingside Undo
                    board[end_row][7] = board[end_row][5] # Put the rook back in the corner
                    board[end_row][5] = "--"              # Empty the inner square
                else: # Queenside Undo
                    board[end_row][0] = board[end_row][3] 
                    board[end_row][3] = "--"

            max_eval = max(max_eval, evaluation)
            alpha = max(alpha, evaluation) # Update White's guaranteed best score
            if beta <= alpha:
                break # PRUNE THIS BRANCH!

        return max_eval
    else:
        min_eval = float("inf")
        valid_moves = engine.get_all_valid_moves(board, "b")
        valid_moves = order_moves(board, valid_moves)
        for move in valid_moves:
            start_coord, end_coord = move
            start_row, start_col = start_coord
            end_row, end_col = end_coord
            captured_piece = board[end_row][end_col]
            moved_piece = board[start_row][start_col]

            board[end_row][end_col] = moved_piece
            board[start_row][start_col] = "--"
            is_castling = moved_piece[1] == 'K' and abs(start_col - end_col) == 2

            # 2. Handle Promotions and Castling
            if moved_piece[1] == "P" and (end_row == 0 or end_row == 7):
                board[end_row][end_col] = moved_piece[0] + "Q"
            if is_castling:
                if end_col == 6: # Kingside
                    board[end_row][5] = board[end_row][7]
                    board[end_row][7] = "--"
                else: # Queenside
                    board[end_row][3] = board[end_row][0]
                    board[end_row][0] = "--"


            # Pass alpha and beta down to the next level
            evaluation = minimax(board, depth - 1, alpha, beta, True)
            
            # 3. Undo the move safely
            board[start_row][start_col] = moved_piece
            board[end_row][end_col] = captured_piece
            
            # 4. Undo the Rook if we simulated a castle!
            if is_castling:
                if end_col == 6: # Kingside Undo
                    board[end_row][7] = board[end_row][5] # Put the rook back in the corner
                    board[end_row][5] = "--"              # Empty the inner square
                else: # Queenside Undo
                    board[end_row][0] = board[end_row][3] 
                    board[end_row][3] = "--"

            min_eval = min(min_eval, evaluation)
            beta = min(beta, evaluation) # Update Black's guaranteed best score
            if beta <= alpha:
                break # PRUNE THIS BRANCH!

        return min_eval
        
def find_best_move(board, color):
    valid_moves = engine.get_all_valid_moves(board, color)

    valid_moves = order_moves(board, valid_moves)

    if valid_moves:
        best_move = valid_moves[0]
    else:
        best_move = None
    
    # Establish the starting alpha and beta benchmarks
    alpha = -float("inf")
    beta = float("inf")
    
    if color == "w":
        total_eval = -float("inf")
    else:
        total_eval = float("inf")
        
    for move in valid_moves:
        start_coord, end_coord = move
        start_row, start_col = start_coord
        end_row, end_col = end_coord
        captured_piece = board[end_row][end_col]
        moved_piece = board[start_row][start_col]

        board[end_row][end_col] = moved_piece
        board[start_row][start_col] = "--"

        is_castling = moved_piece[1] == 'K' and abs(start_col - end_col) == 2

        # 2. Handle Promotions and Castling
        if moved_piece[1] == "P" and (end_row == 0 or end_row == 7):
            board[end_row][end_col] = moved_piece[0] + "Q"
        if is_castling:
            if end_col == 6: # Kingside
                board[end_row][5] = board[end_row][7]
                board[end_row][7] = "--"
            else: # Queenside
                board[end_row][3] = board[end_row][0]
                board[end_row][0] = "--"

        if color == "w":
            # Call minimax with alpha, beta, and depth 3 (or 4!)
            evaluation = minimax(board, 3, alpha, beta, False)
            if evaluation > total_eval:
                total_eval = evaluation
                best_move = move
                alpha = max(alpha, total_eval)
        else:
            # Call minimax with alpha, beta, and depth 3 (or 4!)
            evaluation = minimax(board, 3, alpha, beta, True)
            if evaluation < total_eval:
                total_eval = evaluation
                best_move = move
                beta = min(beta, total_eval)

        # 3. Undo the move safely
        board[start_row][start_col] = moved_piece
        board[end_row][end_col] = captured_piece
        
        # 4. Undo the Rook if we simulated a castle!
        if is_castling:
            if end_col == 6: # Kingside Undo
                board[end_row][7] = board[end_row][5] # Put the rook back in the corner
                board[end_row][5] = "--"              # Empty the inner square
            else: # Queenside Undo
                board[end_row][0] = board[end_row][3] 
                board[end_row][3] = "--"

    return best_move

def order_moves(board, valid_moves):
    scored_moves = []
    for move in valid_moves:
        guess_score = 0
        start_coord, end_coord = move
        start_row, start_col = start_coord
        end_row, end_col = end_coord

        attacker = board[start_row][start_col]
        victim = board[end_row][end_col]

        if victim != "--":
            victim_value = PIECES_VALUES[victim[1]] * 100
            attacker_value = PIECES_VALUES[attacker[1]] * 10
            guess_score = victim_value - attacker_value
        else:
            guess_score = random.random()

        scored_moves.append((move, guess_score))
    
    scored_moves.sort(key=lambda x: x[1], reverse=True)
    sorted_moves = [item[0] for item in scored_moves]
    return sorted_moves
