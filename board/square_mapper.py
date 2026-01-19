import cv2

def get_squares(warped_img):
    """
    Splits a warped 8x8 chessboard image into 64 square images.
    Returns a dictionary mapping 'a1', 'b1', ... to the image snippet.
    """
    h, w = warped_img.shape[:2]
    sq_h, sq_w = h // 8, w // 8
    
    squares = {}
    # Ranks 8 down to 1
    # Files a to h
    for r in range(8):
        rank = 8 - r
        for c in range(8):
            file = chr(ord('a') + c)
            square_id = f"{file}{rank}"
            
            y1, y2 = r * sq_h, (r + 1) * sq_h
            x1, x2 = c * sq_w, (c + 1) * sq_w
            
            square_img = warped_img[y1:y2, x1:x2]
            squares[square_id] = square_img
            
    return squares
