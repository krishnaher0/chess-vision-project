import chess

def is_legal_transition(old_fen, new_fen):
    """
    Checks if moving from old_fen to new_fen represents a legal chess move.
    Note: Vision systems often struggle with castling or en passant without history.
    This is a simplified check.
    """
    try:
        board = chess.Board(old_fen)
        # This is complex because new_fen might be any resulting position.
        # Simple approach: Check if new_fen's pieces could have been reached by any legal move.
        
        # Strip metadata for comparison (just look at the board part)
        new_board_part = new_fen.split(' ')[0]
        
        for move in board.legal_moves:
            board.push(move)
            if board.fen().split(' ')[0] == new_board_part:
                return True, move
            board.pop()
            
        return False, None
    except Exception as e:
        print(f"Validation error: {e}")
        return False, None
