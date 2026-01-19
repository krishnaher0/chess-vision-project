def matrix_to_fen(matrix, active_color='w', castling='KQkq', en_passant='-', halfmove=0, fullmove=1):
    """
    Converts 8x8 matrix to FEN string.
    Example matrix value: 'P', 'r', '.', etc.
    """
    fen_rows = []
    for row in matrix:
        empty_count = 0
        fen_row = ""
        for cell in row:
            if cell == '.':
                empty_count += 1
            else:
                if empty_count > 0:
                    fen_row += str(empty_count)
                    empty_count = 0
                fen_row += cell
        if empty_count > 0:
            fen_row += str(empty_count)
        fen_rows.append(fen_row)
    
    board_part = "/".join(fen_rows)
    return f"{board_part} {active_color} {castling} {en_passant} {halfmove} {fullmove}"
