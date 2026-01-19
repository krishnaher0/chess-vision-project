def build_matrix(squares_dict, piece_detector):
    """
    Original logic for square-by-square detection (Legacy).
    """
    matrix = []
    for r in range(8):
        row = []
        rank = 8 - r
        for c in range(8):
            file = chr(ord('a') + c)
            square_id = f"{file}{rank}"
            square_img = squares_dict[square_id]
            piece = piece_detector.detect(square_img)
            if piece is None:
                row.append('.')
            else:
                color = piece[0]
                type = piece[1].upper() if color == 'w' else piece[1].lower()
                row.append(type)
        matrix.append(row)
    return matrix

def build_matrix_from_detections(detections):
    """
    New logic for Full Board Detection.
    detections: list of {'name': 'white-pawn', 'x': 0.5, 'y': 0.9}
    """
    # Initialize empty 8x8 matrix
    matrix = [['.' for _ in range(8)] for _ in range(8)]
    
    # Map from class name to FEN character
    name_map = {
        'white-pawn': 'P', 'white-knight': 'N', 'white-bishop': 'B', 
        'white-rook': 'R', 'white-queen': 'Q', 'white-king': 'K',
        'black-pawn': 'p', 'black-knight': 'n', 'black-bishop': 'b', 
        'black-rook': 'r', 'black-queen': 'q', 'black-king': 'k',
        # Pattern seen in your Roboflow logs: -Color-Type-
        '-White-Pawn-': 'P', '-White-Knight-': 'N', '-White-Bishop-': 'B',
        '-White-Rook-': 'R', '-White-Queen-': 'Q', '-White-King-': 'K',
        '-Black-Pawn-': 'p', '-Black-Knight-': 'n', '-Black-Bishop-': 'b',
        '-Black-Rook-': 'r', '-Black-Queen-': 'q', '-Black-King-': 'k',
        # Support common variations
        'white_pawn': 'P', 'white_knight': 'N', 'white_bishop': 'B', 
        'white_rook': 'R', 'white_queen': 'Q', 'white_king': 'K',
        'black_pawn': 'p', 'black_knight': 'n', 'black_bishop': 'b', 
        'black_rook': 'r', 'black_queen': 'q', 'black_king': 'k'
    }

    for det in detections:
        name = det['name']
        # x, y are 0.0 to 1.0 (normalized)
        col = int(det['x'] * 8)
        row = int(det['y'] * 8)
        
        # Ensure within bounds
        if 0 <= col < 8 and 0 <= row < 8:
            fen_char = name_map.get(name, '.')
            if fen_char != '.':
                matrix[row][col] = fen_char
                
    return matrix
