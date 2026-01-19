from ultralytics import YOLO
import os

class PieceDetector:
    def __init__(self, model_path='models/pieces.pt'):
        if os.path.exists(model_path):
            self.model = YOLO(model_path)
        else:
            self.model = None
            
    def predict_full_board(self, warped_frame):
        """
        Detects all pieces on a warped 8x8 frame at once.
        Returns a list of detections: [{'name': 'white-pawn', 'x': 0.5, 'y': 0.9}, ...]
        """
        if self.model is None:
            return []
            
        results = self.model(warped_frame)
        detections = []
        
        for result in results:
            for box in result.boxes:
                # Get normalized coordinates (0.0 to 1.0)
                xywhn = box.xywhn[0].tolist() 
                cls_id = int(box.cls[0].item())
                conf = box.conf[0].item()
                
                if conf > 0.3: # Detection threshold - lowered to 0.3 to detect more pieces
                    detections.append({
                        'class_id': cls_id,
                        'name': result.names[cls_id],
                        'confidence': conf,
                        'x': xywhn[0],
                        'y': xywhn[1] + (xywhn[3]/2) # Focus on the BASE of the piece
                    })
        return detections