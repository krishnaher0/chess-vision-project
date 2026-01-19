import cv2
import time

class IPStream:
    def __init__(self, url):
        self.url = url
        self.cap = None

    def start(self):
        print(f"Connecting to {self.url}...")
        self.cap = cv2.VideoCapture(self.url)
        if not self.cap.isOpened():
            print("Error: Could not open video stream")
            return False
        return True

    def get_frame(self):
        if self.cap is None:
            return None
        ret, frame = self.cap.read()
        if not ret:
            print("Failed to grab frame")
            return None
        return frame

    def release(self):
        if self.cap:
            self.cap.release()

if __name__ == "__main__":
    # Test stub
    stream = IPStream("http://192.168.101.3:8080/video")
    if stream.start():
        while True:
            frame = stream.get_frame()
            if frame is not None:
                cv2.imshow("Chess Stream", frame)
            if cv2.waitKey(1) == 27:
                break
        stream.release()
        cv2.destroyAllWindows()
