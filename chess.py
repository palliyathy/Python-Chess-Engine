# Author: Yuvraj Palliyath
# Date: July 5, 2026

import pygame # type: ignore
import sys
import settings
import engine
import ai
import book

pygame.init()

screen = pygame.display.set_mode((settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT))
pygame.display.set_caption("Chess IDE - Step 1")
clock = pygame.time.Clock()

UI_FONT = pygame.font.SysFont("Arial", 20, bold=False)
TITLE_FONT = pygame.font.SysFont("Arial", 28, bold=True)
LABEL_FONT = pygame.font.SysFont("Arial", 14, bold=True)
scroll_y = 0  # Tracks how far down the move list is scrolled

# Game State Variables
selected_square = None # Will hold the (row, col) of the clicked piece
valid_moves = [] # Will hold a list of (row, col) valid destinations
game_status_text = "White to Move"
game_over = False

# Game Settings
is_ai_game = True
human_color = "w"

def get_promotion_choice(screen, color):
    options = ["Q", "R", "B", "N"]

    # Dim the background with a transparent overlay
    overlay = pygame.Surface((settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 150)) 
    screen.blit(overlay, (0, 0))

    # Draw the menu box in the center
    menu_width = 4 * settings.SQUARE_SIZE
    menu_height = settings.SQUARE_SIZE

    board_width = settings.BOARD_SIZE * settings.SQUARE_SIZE
    start_x = (board_width - menu_width) // 2
    start_y = (settings.SCREEN_HEIGHT - menu_height) // 2
    
    pygame.draw.rect(screen, (200, 200, 200), (start_x, start_y, menu_width, menu_height))

    # Draw the 4 piece letters in its own section of the menu
    for i, piece_type in enumerate(options):
        piece_key = color + piece_type
        piece_image = IMAGES[piece_key]

        # Calculate the top-left corner
        box_x = start_x + (i * settings.SQUARE_SIZE)
        box_y = start_y

        screen.blit(piece_image, (box_x, box_y))

    pygame.display.flip()

    # Wait for user to click an option
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            elif event.type == pygame.MOUSEBUTTONDOWN:
                mx, my = pygame.mouse.get_pos()

                if start_y <= my <= start_y + menu_height:
                    if start_x <= mx <= start_x + menu_width:
                        index = (mx - start_x) // settings.SQUARE_SIZE
                        return options[index]


# IMAGE LOADING
IMAGES = {}

def load_images():
    pieces = ["wP", "wR", "wN", "wB", "wQ", "wK", "bP", "bR", "bN", "bB", "bQ", "bK"]
    for piece in pieces:
        # Loads the image ans scales it to the exact size of the squares
        image = pygame.image.load(f"images/{piece}.png")
        IMAGES[piece] = pygame.transform.smoothscale(image, (settings.SQUARE_SIZE, settings.SQUARE_SIZE))

load_images()


my_book = book.OpeningBook("komodo.bin")  # put komodo.bin next to chess.py, or give a full path


# Game Loop
running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        
        # Detect mouse clicks
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if game_over:
                continue

            x, y = pygame.mouse.get_pos()

            if x < settings.BOARD_SIZE * settings.SQUARE_SIZE:
                col = x // settings.SQUARE_SIZE # Converts from pixel coordinates to board coordinates
                row = y // settings.SQUARE_SIZE

                if settings.AUTO_FLIP and not engine.white_to_move:
                    row = 7 - row
                    col = 7 - col
                
                clicked_piece = engine.board[row][col]

                # Check if executing a valid move after clicking a piece
                if valid_moves and (row, col) in valid_moves:
                    old_row, old_col = selected_square
                    moved_piece = engine.board[old_row][old_col]
                    captured_piece = engine.board[row][col]

                    # NOTATION, CASTLING, AND PROMOTIONS
                    is_castling = moved_piece[1] == 'K' and abs(old_col - col) == 2
                    
                    promotion_choice = None
                    if moved_piece[1] == 'P' and (row == 0 or row == 7):
                        # Ask the user what piece they want BEFORE we log the notation!
                        promotion_choice = get_promotion_choice(screen, moved_piece[0])

                    # Generate and record standard notation
                    notation = engine.get_chess_notation(moved_piece, old_col, row, col, captured_piece, is_castling, promotion_choice)
                    engine.move_log.append(notation)
                    
                    # Auto-scroll to bottom
                    # (Divide total moves by 2, rounding up, to get number of rows)
                    move_rows = (len(engine.move_log) + 1) // 2
                    total_text_height = move_rows * 25 + 10
                    log_box_height = settings.SCREEN_HEIGHT - 150
                    if total_text_height > log_box_height:
                        scroll_y = log_box_height - total_text_height

                    # Execute the move on the board
                    if promotion_choice:
                        # If a pawn promoted, place the new chosen piece on the board
                        engine.board[row][col] = moved_piece[0] + promotion_choice
                    else:
                        engine.board[row][col] = moved_piece
                    
                    engine.board[old_row][old_col] = "--"

                    engine.last_move = ((old_row, old_col), (row, col))
                    
                    # Execute Rook Movement during Castle
                    if is_castling:
                        if col == 6: # Kingside Castle
                            engine.board[row][5] = engine.board[row][7]
                            engine.board[row][7] = "--"
                        elif col == 2: # Queenside Castle:
                            engine.board[row][3] = engine.board[row][0]
                            engine.board[row][0] = "--"

                    # Execute En Passant Capture
                    if moved_piece[1] == "P" and (row, col) == engine.en_passant_possible:
                        pawn_dir = -1 if moved_piece[0] == "w" else 1
                        engine.board[row - pawn_dir][col] = "--"

                    # En Passant tracking: did a pawn just double-push?
                    if moved_piece[1] == "P" and abs(row - old_row) == 2:
                        engine.en_passant_possible = ((old_row + row) // 2, col)
                    else:
                        engine.en_passant_possible = None

                    # Update King Trackers
                    if moved_piece == "wK":
                        engine.white_king_location = (row, col)
                    elif moved_piece == "bK":
                        engine.black_king_location = (row, col)

                    # Update Castling Rights
                    engine.update_castling_rights(moved_piece, old_row, old_col)

                    # Reset click state
                    selected_square = None
                    valid_moves = []

                    engine.white_to_move = not engine.white_to_move # Flip the turn

                    print(f"EP: {engine.en_passant_possible} | Castle: {engine.castling_rights}")
                    current_barcode = my_book.get_zobrist_hash(engine.board)
                    print(f"Current Board Barcode: {current_barcode}")

                    # STATUS TEXT & CHECK/CHECKMATE SYMBOLS

                    state_string = str(engine.board) + str(engine.white_to_move) + str(engine.castling_rights) + str(engine.en_passant_possible)
                    engine.board_history.append(state_string)

                    game_over, end_message = engine.check_game_over(engine.board, engine.white_to_move)
                    
                    if game_over:
                        game_status_text = end_message
                        if "Checkmate" in end_message:
                            engine.move_log[-1] += "#"
                    else:
                        if engine.white_to_move:
                            king_r, king_c = engine.white_king_location
                            in_check = engine.square_under_attack(king_r, king_c, "b", engine.board)
                            if in_check:
                                game_status_text = "White in Check!"
                                engine.move_log[-1] += "+" 
                            else:
                                game_status_text = "White to Move"
                        else:
                            king_r, king_c = engine.black_king_location
                            in_check = engine.square_under_attack(king_r, king_c, "w", engine.board)
                            if in_check:
                                game_status_text = "Black in Check!"
                                engine.move_log[-1] += "+" 
                            else:
                                game_status_text = "Black to Move"
                
                elif clicked_piece != "--":
                    # Verify the piece matches the current turn
                    if (engine.white_to_move and clicked_piece[0] == "w") or (not engine.white_to_move and clicked_piece[0] == "b"):
                        selected_square = (row, col)
                        valid_moves = engine.get_valid_moves(clicked_piece, row, col, engine.board)
                    else:
                        # Clicked a piece out of turn
                        selected_square = None
                        valid_moves = []
                else:
                    selected_square = None
                    valid_moves = []

            else:
                pass
        
        # Detect mouse scroll wheel
        elif event.type == pygame.MOUSEWHEEL:
            scroll_y += event.y * 15
            
            # Calculate total height of the text and the height of our box
            move_rows = (len(engine.move_log) + 1) // 2
            total_text_height = move_rows * 25 + 10
            log_box_height = settings.SCREEN_HEIGHT - 150
            
            # Prevent scrolling UP past the top...
            if scroll_y > 0:
                scroll_y = 0
            # Prevent scrolling DOWN past the bottom
            else:
                if total_text_height > log_box_height:
                    min_scroll = log_box_height - total_text_height
                    if scroll_y < min_scroll:
                        scroll_y = min_scroll
                else:
                    # If the text doesn't fill the box yet, no scrolling allowed!
                    scroll_y = 0
    
    

    for row in range(settings.BOARD_SIZE):
        for col in range(settings.BOARD_SIZE):
            # Keeps the checkered pattern accurate
            if (row + col) % 2 == 0:
                color = settings.LIGHT_COLOR
            else:
                color = settings.DARK_COLOR
            
            # Flip the drawing coordinates if it's Black's turn
            if settings.AUTO_FLIP and not engine.white_to_move:
                draw_row = 7 - row
                draw_col = 7 - col
            else:
                draw_row = row
                draw_col = col
            
            # 1. Draw the square
            x_position = draw_col * settings.SQUARE_SIZE
            y_position = draw_row * settings.SQUARE_SIZE
            pygame.draw.rect(screen, color, pygame.Rect(x_position, y_position, settings.SQUARE_SIZE, settings.SQUARE_SIZE))

            if engine.last_move and (row, col) in engine.last_move:
                highlight_surface = pygame.Surface((settings.SQUARE_SIZE, settings.SQUARE_SIZE), pygame.SRCALPHA)
                highlight_surface.fill((255, 255, 0, 100)) # 100 is the transparency level
                screen.blit(highlight_surface, (x_position, y_position))

            # 2. Draw the pieces on top of the square
            piece = engine.board[row][col]
            if piece != "--":
                screen.blit(IMAGES[piece], (x_position, y_position))

            # 3. Draw the labels ON TOP of the pieces!
            label_color = settings.DARK_COLOR if color == settings.LIGHT_COLOR else settings.LIGHT_COLOR
            
            # Draw Ranks (1-8) - Tucked tighter to the top left
            if draw_col == 0:
                rank_text = engine.rows_to_ranks[row]
                rank_surface = LABEL_FONT.render(rank_text, True, label_color)
                screen.blit(rank_surface, (x_position + 2, y_position + 2))
                
            # Draw Files (a-h) - Tucked tighter to the bottom right
            if draw_row == 7:
                file_text = engine.cols_to_files[col]
                file_surface = LABEL_FONT.render(file_text, True, label_color)
                screen.blit(file_surface, (x_position + settings.SQUARE_SIZE - 12, y_position + settings.SQUARE_SIZE - 16))

    if valid_moves:
        for move in valid_moves:
            move_row, move_col = move

            if settings.AUTO_FLIP and not engine.white_to_move:
                draw_row = 7 - move_row
                draw_col = 7 - move_col
            else:
                draw_row = move_row
                draw_col = move_col

            # Create a temporary glass canvas for transparency
            transparent_surface = pygame.Surface((settings.SQUARE_SIZE, settings.SQUARE_SIZE), pygame.SRCALPHA)

            center_x = settings.SQUARE_SIZE // 2
            center_y = settings.SQUARE_SIZE // 2
            circle_color = (0, 0, 0, 100)
            # Draw a semi-transparent black circle
            if engine.board[move_row][move_col] != "--":
                pygame.draw.circle(transparent_surface, circle_color, (center_x, center_y), 35, 7)
            else:
                pygame.draw.circle(transparent_surface, circle_color, (center_x, center_y), 15)

            # Stamp onto main screen
            pixel_x = draw_col * settings.SQUARE_SIZE
            pixel_y = draw_row * settings.SQUARE_SIZE
            screen.blit(transparent_surface, (pixel_x, pixel_y))

    # DRAW THE SIDEBAR
    board_width = settings.BOARD_SIZE * settings.SQUARE_SIZE
    sidebar_rect = pygame.Rect(board_width, 0, settings.SIDEBAR_WIDTH, settings.SCREEN_HEIGHT)
    pygame.draw.rect(screen, settings.SIDEBAR_COLOR, sidebar_rect)

    # Draw Game Status at the top (Make it RED if someone is in Check!)
    text_color = (255, 100, 100) if "Check" in game_status_text else settings.TEXT_COLOR
    
    # Multi-line text wrapping for long messages
    if len(game_status_text) > 15:
        words = game_status_text.split(" ")
        midpoint = len(words) // 2
        
        line1 = " ".join(words[:midpoint])
        line2 = " ".join(words[midpoint:])
        
        # Render the top line BIG, and the bottom line small!
        line1_surface = TITLE_FONT.render(line1, True, text_color)
        line2_surface = UI_FONT.render(line2, True, text_color)  # <--- Changed to UI_FONT
        
        # Draw them stacked 
        screen.blit(line1_surface, (board_width + 20, 10))
        screen.blit(line2_surface, (board_width + 20, 45))
    else:
        # Standard drawing for short messages ("White to Move")
        status_surface = TITLE_FONT.render(game_status_text, True, text_color)
        screen.blit(status_surface, (board_width + 20, 20))

    # Draw Move Log Title
    title_surface = UI_FONT.render("Move History", True, settings.TEXT_COLOR)
    screen.blit(title_surface, (board_width + 20, 80))

    # Define the SHRUNKEN box where text is allowed to exist
    log_rect = pygame.Rect(board_width + 20, 120, settings.SIDEBAR_WIDTH - 40, settings.SCREEN_HEIGHT - 150)
    pygame.draw.rect(screen, (30, 30, 30), log_rect) 

    # Tell Pygame to ONLY draw things inside that box
    screen.set_clip(log_rect)

    # Draw all the moves in neat columns
    for i in range(0, len(engine.move_log), 2):
        turn_string = f"{(i // 2) + 1}."
        white_move = engine.move_log[i]
        black_move = engine.move_log[i+1] if i + 1 < len(engine.move_log) else ""
        
        # Calculate Y position (using i // 2 so it only moves down every pair)
        text_y = log_rect.y + 10 + ((i // 2) * 25) + scroll_y 
        
        if text_y < log_rect.bottom and text_y + 25 > log_rect.top:
            # Column 1: Turn Number (Locked to left edge)
            turn_surface = UI_FONT.render(turn_string, True, settings.TEXT_COLOR)
            screen.blit(turn_surface, (log_rect.x + 5, text_y))
            
            # Column 2: White's Move (Locked 40 pixels in)
            white_surface = UI_FONT.render(white_move, True, settings.TEXT_COLOR)
            screen.blit(white_surface, (log_rect.x + 40, text_y))
            
            # Column 3: Black's Move (Locked 130 pixels in, leaving plenty of room for axb8=Q#)
            if black_move != "":
                black_surface = UI_FONT.render(black_move, True, settings.TEXT_COLOR)
                screen.blit(black_surface, (log_rect.x + 130, text_y))

    screen.set_clip(None)

    pygame.display.flip()
    clock.tick(60)



    # COMPUTER INPUT (The AI Turn)
    if not game_over and is_ai_game and ((engine.white_to_move and human_color == "b") or (not engine.white_to_move and human_color == "w")):
        ai_color = "b" if human_color == "w" else "w"

        # Try the opening book first; only fall back to search if it has nothing for this position
        book_result = my_book.get_book_move(engine.board)
        book_promotion = None
        if book_result is not None:
            start_coord, end_coord, book_promotion = book_result
            ai_move = (start_coord, end_coord)
        else:
            ai_move = ai.find_best_move(engine.board, ai_color)

        if ai_move is not None:
            # Unpack ai_move
            start_coord, end_coord = ai_move
            start_row, start_col = start_coord
            end_row, end_col = end_coord

            moved_piece = engine.board[start_row][start_col]
            captured_piece = engine.board[end_row][end_col]

            # Check for AI Promotion & Castling
            promotion_choice = None
            if moved_piece[1] == 'P' and (end_row == 0 or end_row == 7):
                promotion_choice = book_promotion if book_promotion else "Q"
                
            # Check if the AI King just jumped 2 squares
            is_castling = moved_piece[1] == 'K' and abs(start_col - end_col) == 2

            # 1. Generate notation (Pass our new is_castling variable instead of False!)
            notation = engine.get_chess_notation(moved_piece, start_col, end_row, end_col, captured_piece, is_castling, promotion_choice)
            engine.move_log.append(notation)

            # 2. Move the piece physically on the board
            if promotion_choice:
                engine.board[end_row][end_col] = moved_piece[0] + promotion_choice
            else:
                engine.board[end_row][end_col] = moved_piece
                
            engine.board[start_row][start_col] = "--"
            
            # 2b. Execute Rook Movement during Castle for the AI
            if is_castling:
                if end_col == 6: # Kingside Castle
                    engine.board[end_row][5] = engine.board[end_row][7]
                    engine.board[end_row][7] = "--"
                elif end_col == 2: # Queenside Castle
                    engine.board[end_row][3] = engine.board[end_row][0]
                    engine.board[end_row][0] = "--"
            
            # 3. Save last move for visual yellow highlighting
            engine.last_move = ((start_row, start_col), (end_row, end_col))

            # 4. Crucial: Update AI King tracking location if the King moved
            if moved_piece == "wK":
                engine.white_king_location = (end_row, end_col)
            elif moved_piece == "bK":
                engine.black_king_location = (end_row, end_col)

            # 4b. Update castling rights - this was missing before, which is what let
            # a king/rook that the AI moved keep "castling rights" forever, allowing
            # a wandered-off king to later jump straight to g1/c1/g8/c8.
            engine.update_castling_rights(moved_piece, start_row, start_col)

            # 5. Clear old human selected dots from screen
            selected_square = None
            valid_moves = []

            # 6. Flip the turn back to the human player
            engine.white_to_move = not engine.white_to_move

            # 7. Check if the game is over now or update Check status text
            game_over, end_message = engine.check_game_over(engine.board, engine.white_to_move)
            if game_over:
                game_status_text = end_message
            else:
                # Update status text if human is in check
                if engine.white_to_move:
                    king_r, king_c = engine.white_king_location
                    if engine.square_under_attack(king_r, king_c, "b", engine.board):
                        game_status_text = "White in Check!"
                    else:
                        game_status_text = "White to Move"
                else:
                    king_r, king_c = engine.black_king_location
                    if engine.square_under_attack(king_r, king_c, "w", engine.board):
                        game_status_text = "Black in Check!"
                    else:
                        game_status_text = "Black to Move"

pygame.quit()
sys.exit()