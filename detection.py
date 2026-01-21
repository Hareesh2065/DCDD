from ultralytics import YOLO
import cv2
import numpy as np

class PPEDetector:
    
    def __init__(self, model_path='yolov8n.pt'):
        print("🔄 Loading YOLO model...")
        try:
            self.model = YOLO(model_path)
            print("✅ YOLO model loaded successfully!")
        except Exception as e:
            print(f"❌ Error loading model: {e}")
            raise
        
        self.required_ppe = ['helmet', 'vest', 'gloves', 'shoes']
        
        self.ppe_mapping = {
            'person': 'person',
            'helmet': 'helmet',
            'vest': 'vest',
            'gloves': 'gloves',
            'shoes': 'shoes',
            'goggles': 'goggles',
            'uniform': 'uniform'
        }
    
    def detect_ppe(self, frame):
        """
        Detect PPE in a video frame
        
        Args:
            frame: Video frame (numpy array)
            
        Returns:
            dict: Detection results with compliance status
        """
        results = self.model(frame, verbose=False)
        
        detected_items = {
            'person': False,
            'helmet': False,
            'vest': False,
            'gloves': False,
            'shoes': False,
            'goggles': False,
            'uniform': False
        }
        
        confidences = []
        
        for result in results:
            boxes = result.boxes
            for box in boxes:
                cls_id = int(box.cls[0])
                confidence = float(box.conf[0])
                class_name = result.names[cls_id].lower()
                
                confidences.append(confidence)
                if 'person' in class_name:
                    detected_items['person'] = True
                elif any(word in class_name for word in ['helmet', 'hardhat', 'hat']):
                    detected_items['helmet'] = True
                elif any(word in class_name for word in ['vest', 'jacket', 'coat']):
                    detected_items['vest'] = True
                elif 'glove' in class_name:
                    detected_items['gloves'] = True
                elif any(word in class_name for word in ['shoe', 'boot', 'footwear']):
                    detected_items['shoes'] = True
                elif any(word in class_name for word in ['goggles', 'glasses', 'eyewear']):
                    detected_items['goggles'] = True
        
        missing_items = []
        for item in self.required_ppe:
            if not detected_items[item]:
                missing_items.append(item)
        
        avg_confidence = np.mean(confidences) if confidences else 0.0
        
        if detected_items['person']:
            if len(missing_items) == 0:
                status = 'ALLOWED'
                severity = 'NONE'
            else:
                status = 'DEFAULTER'
                if len(missing_items) >= 3:
                    severity = 'HIGH'
                elif len(missing_items) == 2:
                    severity = 'MEDIUM'
                else:
                    severity = 'LOW'
        else:
            status = 'NO_PERSON'
            severity = 'NONE'
        
        return {
            'person': detected_items['person'],
            'helmet': detected_items['helmet'],
            'vest': detected_items['vest'],
            'gloves': detected_items['gloves'],
            'shoes': detected_items['shoes'],
            'goggles': detected_items['goggles'],
            'uniform': detected_items['uniform'],
            'status': status,
            'missing_items': ','.join(missing_items),
            'confidence': round(avg_confidence, 2),
            'severity': severity,
            'detected_boxes': results[0] if results else None
        }
    
    def draw_detections(self, frame, detection_result):
        """
        Draw bounding boxes and status on frame
        
        Args:
            frame: Original video frame
            detection_result: Result from detect_ppe()
            
        Returns:
            Annotated frame with bounding boxes and status
        """
        annotated_frame = frame.copy()
        
        if detection_result['detected_boxes'] is not None:
            annotated_frame = detection_result['detected_boxes'].plot()
        
        status = detection_result['status']
        if status == 'ALLOWED':
            color = (0, 255, 0)  
            text = "✓ ALLOWED - All PPE Detected"
        elif status == 'DEFAULTER':
            color = (0, 0, 255)  
            missing = detection_result['missing_items']
            text = f"✗ DEFAULTER - Missing: {missing}"
        else:
            color = (255, 255, 255)  
            text = "No Person Detected"
        
        overlay = annotated_frame.copy()
        cv2.rectangle(overlay, (10, 10), (850, 90), (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.6, annotated_frame, 0.4, 0, annotated_frame)
        
        cv2.putText(annotated_frame, text, (20, 55), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.9, color, 2, cv2.LINE_AA)
        
        y_pos = 120
        checklist_items = [
            ('Helmet', detection_result['helmet']),
            ('Vest', detection_result['vest']),
            ('Gloves', detection_result['gloves']),
            ('Shoes', detection_result['shoes'])
        ]
        
        for item_name, detected in checklist_items:
            item_color = (0, 255, 0) if detected else (0, 0, 255)
            status_symbol = "✓" if detected else "✗"
            
            cv2.rectangle(annotated_frame, (10, y_pos-25), (200, y_pos+5), (0, 0, 0), -1)
            
            text_line = f"{status_symbol} {item_name}"
            cv2.putText(annotated_frame, text_line, (20, y_pos), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, item_color, 2, cv2.LINE_AA)
            y_pos += 40
        
        conf_text = f"Confidence: {detection_result['confidence']:.0%}"
        cv2.putText(annotated_frame, conf_text, (20, y_pos + 20), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2, cv2.LINE_AA)
        
        return annotated_frame


if __name__ == "__main__":
    print("Testing PPE Detector...")
    
    detector = PPEDetector()
    
    print("\n🎥 Opening webcam for testing...")
    print("Press 'q' to quit")
    
    cap = cv2.VideoCapture(0)
    
    if not cap.isOpened():
        print("❌ Could not open webcam")
        exit()
    
    while True:
        ret, frame = cap.read()
        if not ret:
            print("❌ Failed to grab frame")
            break
        
        
        detection = detector.detect_ppe(frame)
        
        
        annotated_frame = detector.draw_detections(frame, detection)
        
        
        cv2.imshow('PPE Detection Test', annotated_frame)
        
        print(f"Status: {detection['status']}, Missing: {detection['missing_items']}")
        
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
    
    cap.release()
    cv2.destroyAllWindows()
    print("\n✅ Test completed!")