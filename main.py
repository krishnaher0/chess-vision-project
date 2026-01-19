import cv2
import numpy as np
import time
from camera.ip_stream import IPStream
from detection.board_detector import BoardDetector
from detection.piece_detector import PieceDetector
from detection.perspective import four_point_transform
from board.square_mapper import get_squares
from board.state_builder import build_matrix
from logic.fen_generator import matrix_to_fen
from utils.stability_filter import StabilityFilter

def main():
    # 1. Initialize components
    # Replace URL with your IP Webcam address
    stream = IPStream("http://192.168.101.3:8080/video") 
    board_detector = BoardDetector('models/boards.pt')
    piece_detector = PieceDetector('models/pieces.pt')
    stability = StabilityFilter(threshold=10)
    
    if not stream.start():
        return

    print("Pipeline started. Press 'q' to quit.")

    current_fen = ""
    
    while True:
        frame = stream.get_frame()
        if frame is None:
            break

        # 2. Detect Board
        bbox, conf = board_detector.detect(frame)
        
        if bbox:
            # For this MVP, we assume bbox is [x1, y1, x2, y2]
            # In real YOLO, you'd get 4 corners for better perspective
            # Here we simulate corner extraction from bbox for simplicity
            x1, y1, x2, y2 = map(int, bbox)
            corners = np.array([[x1, y1], [x2, y1], [x2, y2], [x1, y2]], dtype="float32")
            
            # 3. Warp Perspective
            warped = four_point_transform(frame, corners)
            
            # 4. Map Squares
            squares = get_squares(warped)
            
            # 5. Build State Matrix
            matrix = build_matrix(squares, piece_detector)
            
            # 6. Generate FEN
            raw_fen = matrix_to_fen(matrix)
            
            # 7. Stability Filter
            stable_fen, changed = stability.update(raw_fen)
            
            if changed:
                current_fen = stable_fen
                print(f"New Board State Detected: {current_fen}")
            
            # UI Feedback
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
            cv2.putText(frame, f"FEN: {current_fen}", (10, 30), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            
            cv2.imshow("Warped Board", warped)

        cv2.imshow("Chess Vision - Main", frame)
        time.sleep(0.5)  # Add this to slow down frame processing
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    stream.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
