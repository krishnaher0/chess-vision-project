import cv2
import numpy as np
import os
from camera.ip_stream import IPStream
from detection.board_detector import BoardDetector
from detection.piece_detector import PieceDetector
from detection.perspective import four_point_transform
from board.square_mapper import get_squares
from board.state_builder import build_matrix_from_detections
from logic.fen_generator import matrix_to_fen
from utils.stability_filter import StabilityFilter


def draw_chessboard_with_fen(fen, size=400):
    """
    Draw a simple chessboard visualization from FEN string
    """
    board = np.ones((size, size, 3), dtype=np.uint8) * 240
    square_size = size // 8

    # Unicode chess pieces
    pieces_unicode = {
        'r': '\u265C', 'n': '\u265E', 'b': '\u265D',
        'q': '\u265B', 'k': '\u265A', 'p': '\u265F',
        'R': '\u2656', 'N': '\u2658', 'B': '\u2657',
        'Q': '\u2655', 'K': '\u2654', 'P': '\u2659'
    }

    # Piece names for text display
    pieces_names = {
        'r': 'r', 'n': 'n', 'b': 'b', 'q': 'q', 'k': 'k', 'p': 'p',
        'R': 'R', 'N': 'N', 'B': 'B', 'Q': 'Q', 'K': 'K', 'P': 'P'
    }

    # Draw checkerboard pattern
    for row in range(8):
        for col in range(8):
            x1 = col * square_size
            y1 = row * square_size
            x2 = x1 + square_size
            y2 = y1 + square_size

            # Alternate colors
            if (row + col) % 2 == 0:
                color = (240, 217, 181)  # Light square
            else:
                color = (181, 136, 99)   # Dark square

            cv2.rectangle(board, (x1, y1), (x2, y2), color, -1)
            cv2.rectangle(board, (x1, y1), (x2, y2), (100, 100, 100), 1)

    # Parse FEN and place pieces
    fen_board = fen.split(' ')[0]  # Get just the board position part
    rows = fen_board.split('/')

    for row_idx, row in enumerate(rows):
        col_idx = 0
        for char in row:
            if char.isdigit():
                col_idx += int(char)
            else:
                x = col_idx * square_size + square_size // 2
                y = row_idx * square_size + square_size // 2

                # Draw piece symbol
                piece_name = pieces_names.get(char, '?')
                color = (255, 255, 255) if char.isupper() else (0, 0, 0)

                cv2.putText(board, piece_name, (x - 10, y + 10),
                           cv2.FONT_HERSHEY_SIMPLEX, 1.0, color, 2)
                col_idx += 1

    # Add coordinate labels
    for i in range(8):
        # Files (a-h)
        file_label = chr(97 + i)
        cv2.putText(board, file_label, (i * square_size + square_size//2 - 5, size - 5),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 0), 1)
        # Ranks (8-1)
        rank_label = str(8 - i)
        cv2.putText(board, rank_label, (5, i * square_size + square_size//2 + 5),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 0), 1)

    return board


def create_info_panel(fen, stability_count, width=800, height=150):
    """
    Create an information panel showing FEN and game details
    """
    panel = np.ones((height, width, 3), dtype=np.uint8) * 240

    # Parse FEN components
    fen_parts = fen.split(' ')
    board_pos = fen_parts[0] if len(fen_parts) > 0 else "?"
    active_color = fen_parts[1] if len(fen_parts) > 1 else "?"
    castling = fen_parts[2] if len(fen_parts) > 2 else "?"

    # Title
    cv2.putText(panel, "Chess Position Analysis", (10, 30),
               cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 2)

    # FEN display
    cv2.putText(panel, f"FEN: {fen[:60]}...", (10, 60),
               cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)

    # Game info
    color_name = "White" if active_color == 'w' else "Black"
    cv2.putText(panel, f"Turn: {color_name}", (10, 90),
               cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 100, 0), 1)

    cv2.putText(panel, f"Castling: {castling}", (200, 90),
               cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 100, 0), 1)

    cv2.putText(panel, f"Stability: {stability_count}/10", (400, 90),
               cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 100, 0), 1)

    # Instructions
    cv2.putText(panel, "Press 'q' to quit | 's' to save screenshot", (10, 120),
               cv2.FONT_HERSHEY_SIMPLEX, 0.4, (100, 100, 100), 1)

    return panel


def main():
    print("="*60)
    print("Chess Board Detection System")
    print("="*60)

    # Use IP address from mobile IP Webcam app
    # The app shows: http://192.168.101.3:8080
    # We need to add /video to get the video stream
    ip_address = "http://192.168.101.3:8080/video"

    print(f"\nConnecting to: {ip_address}")
    print("Note: Make sure IP Webcam app is running on your phone!")

    # Initialize components
    stream = IPStream(ip_address)

    # Check if models exist
    board_model_path = 'models/boards.pt'
    piece_model_path = 'models/pieces.pt'

    if not os.path.exists(board_model_path):
        print(f"\n⚠️  WARNING: Board detection model not found at {board_model_path}")
        print("   The system will run but won't detect boards automatically.")
        print("   Please train/obtain a YOLO model for board detection.\n")

    if not os.path.exists(piece_model_path):
        print(f"⚠️  WARNING: Piece detection model not found at {piece_model_path}")
        print("   The system will run but won't detect pieces automatically.")
        print("   Please train/obtain a YOLO model for piece detection.\n")

    board_detector = BoardDetector(board_model_path)
    piece_detector = PieceDetector(piece_model_path)
    stability = StabilityFilter(threshold=10)

    if not stream.start():
        print("❌ Failed to connect to camera. Please check:")
        print("   1. IP Webcam app is running on your phone")
        print("   2. Phone and computer are on the same network")
        print("   3. The IP address is correct")
        return

    print("\n✅ Camera connected successfully!")
    print("\nControls:")
    print("  'q' - Quit")
    print("  's' - Save screenshot")
    print("\n" + "="*60 + "\n")

    current_fen = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
    frame_count = 0

    while True:
        frame = stream.get_frame()
        if frame is None:
            print("Lost connection to camera...")
            break

        frame_count += 1
        display_frame = frame.copy()
        warped_display = None
        detected_pieces_viz = None

        # Detect Board
        bbox, conf = board_detector.detect(frame)

        if bbox:
            x1, y1, x2, y2 = map(int, bbox)
            corners = np.array([[x1, y1], [x2, y1], [x2, y2], [x1, y2]], dtype="float32")

            try:
                # Warp perspective
                warped = four_point_transform(frame, corners)
                warped_display = warped.copy()

                # Detect pieces on warped board
                detections = piece_detector.predict_full_board(warped)

                # Visualize detections on warped board
                h, w = warped.shape[:2]
                detected_pieces_viz = warped.copy()

                for det in detections:
                    px = int(det['x'] * w)
                    py = int(det['y'] * h)

                    # Draw circle at detection point
                    cv2.circle(detected_pieces_viz, (px, py), 8, (0, 255, 0), -1)
                    cv2.circle(detected_pieces_viz, (px, py), 10, (0, 0, 255), 2)

                    # Draw piece name
                    piece_name = det['name'].replace('-', ' ').title()
                    cv2.putText(detected_pieces_viz, piece_name, (px - 30, py - 15),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 2)
                    cv2.putText(detected_pieces_viz, piece_name, (px - 30, py - 15),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 255), 1)

                # Build matrix and generate FEN
                matrix = build_matrix_from_detections(detections)
                raw_fen = matrix_to_fen(matrix)

                # Stability filter
                stable_fen, changed = stability.update(raw_fen)

                if changed:
                    current_fen = stable_fen
                    print(f"[Frame {frame_count}] New position detected: {current_fen}")

                # Draw bounding box on main frame
                cv2.rectangle(display_frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                cv2.putText(display_frame, f"Board detected ({conf:.2f})", (x1, y1 - 10),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

            except Exception as e:
                print(f"Error processing frame: {e}")
        else:
            # No board detected
            cv2.putText(display_frame, "Searching for chess board...", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)

        # Create digital board visualization
        digital_board = draw_chessboard_with_fen(current_fen, size=400)

        # Create info panel
        info_panel = create_info_panel(current_fen, stability.count, width=display_frame.shape[1])

        # Combine displays
        # Top row: Camera feed
        top_row = display_frame

        # Middle row: Info panel
        middle_row = info_panel

        # Bottom row: Warped board, Detected pieces, Digital board
        bottom_height = 400
        bottom_width = display_frame.shape[1]
        bottom_row = np.ones((bottom_height, bottom_width, 3), dtype=np.uint8) * 200

        # Calculate positions for three panels
        panel_width = bottom_width // 3

        # Panel 1: Warped board
        if warped_display is not None:
            warped_resized = cv2.resize(warped_display, (panel_width, bottom_height))
            bottom_row[:, 0:panel_width] = warped_resized
            cv2.putText(bottom_row, "Detected Board", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        else:
            cv2.putText(bottom_row, "No board detected", (10, bottom_height//2),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (100, 100, 100), 2)

        # Panel 2: Detected pieces
        if detected_pieces_viz is not None:
            pieces_resized = cv2.resize(detected_pieces_viz, (panel_width, bottom_height))
            bottom_row[:, panel_width:panel_width*2] = pieces_resized
            cv2.putText(bottom_row, "Detected Pieces", (panel_width + 10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        else:
            cv2.putText(bottom_row, "No pieces detected", (panel_width + 10, bottom_height//2),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (100, 100, 100), 2)

        # Panel 3: Digital board
        digital_resized = cv2.resize(digital_board, (panel_width, bottom_height))
        bottom_row[:, panel_width*2:] = digital_resized
        cv2.putText(bottom_row, "Digital Board (FEN)", (panel_width*2 + 10, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2)

        # Stack all rows vertically
        combined = np.vstack([top_row, middle_row, bottom_row])

        # Display
        cv2.imshow("Chess Detection System", combined)

        # Handle keyboard input
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            print("\nShutting down...")
            break
        elif key == ord('s'):
            filename = f"chess_screenshot_{frame_count}.jpg"
            cv2.imwrite(filename, combined)
            print(f"Screenshot saved: {filename}")

    stream.release()
    cv2.destroyAllWindows()
    print("✅ Application closed successfully")


if __name__ == "__main__":
    main()
