from ultralytics import YOLO
import cv2
import os

class BoardDetector:
    def __init__(self, model_path='models/board.pt'):
        if os.path.exists(model_path):
            self.model = YOLO(model_path)
        else:
            print(f"Warning: {model_path} not found. Using stub detector.")
            self.model = None

    def detect(self, frame):
        if self.model is None:
            # Placeholder: return a full frame crop as a fake board
            h, w = frame.shape[:2]
            return [0, 0, w, h], 1.0 # BBox and confidence
        
        results = self.model(frame)
        # Assuming class 0 is chessboard
        for result in results:
            for box in result.boxes:
                if int(box.cls) == 0: # Adjust if your class index is different
                    return box.xyxy[0].tolist(), box.conf[0].item()
        return None, 0.0
