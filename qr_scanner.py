import cv2
import json
import numpy as np

class QRScanner:
    
    def __init__(self):
        self.last_scanned = None
        self.qr_detector = cv2.QRCodeDetector()
        print("✅ QR Scanner initialized (using OpenCV)")
    
    def scan_qr_from_frame(self, frame):
        """
        Scan QR code from video frame using OpenCV
        
        Args:
            frame: OpenCV frame/image
            
        Returns:
            tuple: (employee_data dict, annotated_frame)
        """
        try:
            data, bbox, _ = self.qr_detector.detectAndDecode(frame)
            
            if data:
                try:
                    employee_data = json.loads(data)
                    
                    if bbox is not None:
                        bbox = bbox.astype(int)
                        cv2.polylines(frame, [bbox], True, (0, 255, 0), 3)
                        
                        x = int(bbox[0][0][0])
                        y = int(bbox[0][0][1])
                        
                        cv2.rectangle(frame, (x, y - 80), (x + 400, y - 5), (0, 0, 0), -1)
                        
                        cv2.putText(frame, f"Employee: {employee_data.get('name', 'Unknown')}", 
                                  (x + 5, y - 55), cv2.FONT_HERSHEY_SIMPLEX, 
                                  0.6, (0, 255, 0), 2)
                        cv2.putText(frame, f"Code: {employee_data.get('emp_code', 'N/A')}", 
                                  (x + 5, y - 30), cv2.FONT_HERSHEY_SIMPLEX, 
                                  0.6, (0, 255, 0), 2)
                        cv2.putText(frame, f"Dept: {employee_data.get('department', 'N/A')}", 
                                  (x + 5, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 
                                  0.5, (0, 255, 0), 2)
                    
                    return employee_data, frame
                    
                except json.JSONDecodeError:
                    print("❌ Invalid QR code format")
                    cv2.putText(frame, "Invalid QR Code", (50, 50), 
                              cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
                    return None, frame
            
            return None, frame
            
        except Exception as e:
            print(f"❌ Error scanning QR: {e}")
            return None, frame
    
    def draw_scan_indicator(self, frame, scanning=True):
        """Draw scanning indicator on frame"""
        h, w = frame.shape[:2]
        
        corner_length = 50
        thickness = 3
        color = (0, 255, 0) if scanning else (128, 128, 128)
        
        cv2.line(frame, (50, 50), (50 + corner_length, 50), color, thickness)
        cv2.line(frame, (50, 50), (50, 50 + corner_length), color, thickness)
        
        cv2.line(frame, (w - 50, 50), (w - 50 - corner_length, 50), color, thickness)
        cv2.line(frame, (w - 50, 50), (w - 50, 50 + corner_length), color, thickness)
        
        cv2.line(frame, (50, h - 50), (50 + corner_length, h - 50), color, thickness)
        cv2.line(frame, (50, h - 50), (50, h - 50 - corner_length), color, thickness)
        
        cv2.line(frame, (w - 50, h - 50), (w - 50 - corner_length, h - 50), color, thickness)
        cv2.line(frame, (w - 50, h - 50), (w - 50, h - 50 - corner_length), color, thickness)
        
        text = "Position QR Code within frame"
        text_size = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2)[0]
        text_x = (w - text_size[0]) // 2
        
        cv2.rectangle(frame, (text_x - 10, 10), (text_x + text_size[0] + 10, 50), (0, 0, 0), -1)
        cv2.putText(frame, text, (text_x, 35), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
        
        return frame


if __name__ == "__main__":
    print("Testing QR Scanner with OpenCV...")
    print("Hold a QR code up to your webcam")
    print("Press 'q' to quit")
    
    scanner = QRScanner()
    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    
    if not cap.isOpened():
        print("❌ Could not open camera")
        exit()
    
    while True:
        ret, frame = cap.read()
        if not ret:
            print("❌ Failed to read frame")
            break
        
        frame = scanner.draw_scan_indicator(frame)
        
        employee_data, frame = scanner.scan_qr_from_frame(frame)
        
        if employee_data:
            print(f"✅ Scanned: {employee_data}")
        
        cv2.imshow('QR Scanner Test', frame)
        
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
    
    cap.release()
    cv2.destroyAllWindows()
    print("\n✅ QR Scanner test completed!")