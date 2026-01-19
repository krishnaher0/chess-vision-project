import cv2
import numpy as np
import os
import time
from threading import Thread, Lock
from flask import Flask, render_template, Response, send_from_directory
from flask_socketio import SocketIO, emit

# Import your existing modules
from camera.ip_stream import IPStream
from detection.board_detector import BoardDetector
from detection.piece_detector import PieceDetector
from detection.perspective import four_point_transform
from board.square_mapper import get_squares
from board.state_builder import build_matrix, build_matrix_from_detections
from logic.fen_generator import matrix_to_fen
from utils.stability_filter import StabilityFilter

app = Flask(__name__, static_folder='frontend')
socketio = SocketIO(app, cors_allowed_origins="*")

# Thread safety for frame and data
frame_lock = Lock()
output_frame = None
warped_frame = None
current_data = {
    "fen": "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
    "stability": 0,
    "move": "-"
}

# --- Vision Worker Thread ---
def vision_worker():
    global output_frame, warped_frame, current_data

    print("[Vision] Starting IP Stream...")
    # Update this with your actual phone IP
    stream = IPStream("http://192.168.101.3:8080/video") 
    board_detector = BoardDetector('models/boards.pt')
    piece_detector = PieceDetector('models/pieces.pt')
    stability = StabilityFilter(threshold=30) # Increased for better stability - requires 30 consecutive identical positions
    
    while True:
        if not stream.start():
            print("[Vision] Error: Could not connect to stream. Retrying in 5 seconds...")
            time.sleep(5)
            continue

        print("[Vision] Stream connected successfully!")
        while True:
            frame = stream.get_frame()
            if frame is None:
                print("[Vision] Lost connection. Retrying...")
                stream.release()
                break

            # Process the frame
            bbox, conf = board_detector.detect(frame)
            
            if bbox:
                x1, y1, x2, y2 = map(int, bbox)
                corners = np.array([[x1, y1], [x2, y1], [x2, y2], [x1, y2]], dtype="float32")
                
                try:
                    warped = four_point_transform(frame, corners)
                    
                    # Detect pieces on warped board
                    detections = piece_detector.predict_full_board(warped)

                    # Draw detections on warped board for visualization
                    h, w = warped.shape[:2]
                    square_h = h // 8
                    square_w = w // 8

                    for det in detections:
                        # Convert normalized back to pixels
                        px = int(det['x'] * w)
                        py = int(det['y'] * h)

                        # Draw bounding box (approximate based on piece position)
                        box_size = int(min(square_w, square_h) * 0.8)
                        x1_box = px - box_size // 2
                        y1_box = py - box_size // 2
                        x2_box = px + box_size // 2
                        y2_box = py + box_size // 2

                        # Draw box
                        cv2.rectangle(warped, (x1_box, y1_box), (x2_box, y2_box), (0, 255, 0), 2)

                        # Draw center point
                        cv2.circle(warped, (px, py), 5, (0, 0, 255), -1)

                        # Draw piece label with confidence score
                        conf_score = det.get('confidence', 0)
                        label = f"{det['name'].replace('-', ' ')} {conf_score:.2f}"
                        label_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.4, 1)[0]

                        # Background rectangle for text
                        cv2.rectangle(warped,
                                    (x1_box, y1_box - label_size[1] - 6),
                                    (x1_box + label_size[0] + 4, y1_box - 2),
                                    (0, 255, 0), -1)

                        # Text
                        cv2.putText(warped, label, (x1_box + 2, y1_box - 4),
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 0), 1)

                    matrix = build_matrix_from_detections(detections)
                    raw_fen = matrix_to_fen(matrix)
                    
                    stable_fen, changed = stability.update(raw_fen)
                    
                    # Update shared data
                    current_data["stability"] = stability.count
                    if changed:
                        current_data["fen"] = stable_fen
                        socketio.emit('update_board', current_data)
                    
                    # Visualization for the UI feed
                    cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 3)
                    cv2.putText(frame, f"Board detected | {len(detections)} pieces found",
                               (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

                    # Update warped frame with detections drawn on it
                    with frame_lock:
                        warped_frame = warped.copy()

                except Exception as e:
                    print(f"[Vision] Processing error: {e}")

            # Update output frames
            with frame_lock:
                # Add timestamp or info on frame
                cv2.putText(frame, f"FEN: {current_data['fen'].split(' ')[0]}", (10, 30),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                output_frame = frame.copy()

# --- Flask Routes ---
@app.route('/')
def index():
    return send_from_directory('frontend', 'index.html')

@app.route('/<path:path>')
def static_files(path):
    return send_from_directory('frontend', path)

def generate(source='main'):
    global output_frame, warped_frame, frame_lock
    while True:
        with frame_lock:
            img = output_frame if source == 'main' else warped_frame
            if img is None:
                time.sleep(0.01) # Prevent busy-waiting
                continue
            (flag, encodedImage) = cv2.imencode(".jpg", img)
            if not flag:
                time.sleep(0.01)
                continue
        
        yield(b'--frame\r\n' b'Content-Type: image/jpeg\r\n\r\n' + 
              bytearray(encodedImage) + b'\r\n')
        time.sleep(0.03) # Limit to ~30 FPS to save CPU

@app.route('/video_feed')
def video_feed():
    return Response(generate(source='main'),
                    mimetype='multipart/x-mixed-replace; boundary=frame')

def generate_warped():
    global warped_frame, frame_lock
    while True:
        with frame_lock:
            if warped_frame is None:
                time.sleep(0.01)
                continue
            (flag, encodedImage) = cv2.imencode(".jpg", warped_frame)
            if not flag:
                time.sleep(0.01)
                continue
        
        yield(b'--frame\r\n' b'Content-Type: image/jpeg\r\n\r\n' + 
              bytearray(encodedImage) + b'\r\n')
        time.sleep(0.05)

@app.route('/warped_feed')
def warped_feed():
    return Response(generate_warped(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')

@socketio.on('connect')
def handle_connect():
    print("[Server] Client connected")
    emit('update_board', current_data)

if __name__ == "__main__":
    # Start vision worker as a background thread
    t = Thread(target=vision_worker)
    t.daemon = True
    t.start()
    
    # Start web server
    print("[Server] Starting web server on http://localhost:5001")
    socketio.run(app, host='0.0.0.0', port=5001, debug=False)
