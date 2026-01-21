from flask import Flask, render_template, Response, jsonify, request, redirect, url_for, send_file
import cv2
from detection import PPEDetector
from database import DCDDDatabase
from qr_database import QRDatabase
from qr_generator import QRCodeGenerator
from qr_scanner import QRScanner
import time
from datetime import datetime
import os
import json
app = Flask(__name__)
print("🚀 Initializing DCDD System...")
detector = PPEDetector()
db = DCDDDatabase()
qr_db = QRDatabase()
qr_generator = QRCodeGenerator()
qr_scanner = QRScanner()
os.makedirs('static/images/violations', exist_ok=True)
os.makedirs('static/qr_codes', exist_ok=True)
print("✅ Directories created")
camera = None
last_detection_time = 0
last_qr_scan_time = 0
current_employee = None
DETECTION_INTERVAL = 2
QR_SCAN_INTERVAL = 3

def get_camera():
    global camera
    if camera is None or not camera.isOpened():
        camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        camera.set(cv2.CAP_PROP_FPS, 30)
    return camera

def generate_frames():
    global last_detection_time, last_qr_scan_time, current_employee
    
    cam = get_camera()
    
    if not cam.isOpened():
        print("❌ Could not open camera")
        return
    
    while True:
        success, frame = cam.read()
        if not success:
            print("❌ Failed to read frame")
            break
        
        current_time = time.time()
        
        if current_time - last_qr_scan_time >= QR_SCAN_INTERVAL:
            employee_data, frame = qr_scanner.scan_qr_from_frame(frame)
            
            if employee_data:
                current_employee = employee_data
                print(f"✅ QR Scanned: {employee_data['name']}")
                last_qr_scan_time = current_time
        
        if current_time - last_detection_time >= DETECTION_INTERVAL:
            try:
                detection_result = detector.detect_ppe(frame)
                
                if detection_result['person']:
                    image_path = ''
                    if detection_result['status'] == 'DEFAULTER':
                        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                        image_path = f'static/images/violations/violation_{timestamp}.jpg'
                        cv2.imwrite(image_path, frame)
                        detection_result['image_path'] = image_path
                    
                    db.log_detection(detection_result)
                    
                    if current_employee:
                        qr_db.log_employee_scan(
                            current_employee['emp_code'],
                            current_employee['name'],
                            detection_result['status'],
                            detection_result['missing_items']
                        )
                        print(f"✅ Employee scan logged: {current_employee['name']} - {detection_result['status']}")
                
                frame = detector.draw_detections(frame, detection_result)
                
                if current_employee:
                    cv2.rectangle(frame, (10, frame.shape[0] - 100), (400, frame.shape[0] - 10), (0, 0, 0), -1)
                    cv2.putText(frame, f"Employee: {current_employee['name']}", 
                              (20, frame.shape[0] - 70), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                    cv2.putText(frame, f"Code: {current_employee['emp_code']}", 
                              (20, frame.shape[0] - 45), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                    cv2.putText(frame, f"Dept: {current_employee.get('department', 'N/A')}", 
                              (20, frame.shape[0] - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
                
                last_detection_time = current_time
                
            except Exception as e:
                print(f"❌ Error in detection: {e}")
        else:
            frame = qr_scanner.draw_scan_indicator(frame)
        
        try:
            ret, buffer = cv2.imencode('.jpg', frame)
            if not ret:
                continue
            
            frame_bytes = buffer.tobytes()
            
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
        except Exception as e:
            print(f"❌ Error encoding frame: {e}")
            break

@app.route('/')
def index():
    """Main dashboard page"""
    return render_template('index.html')

@app.route('/video_feed')
def video_feed():
    """Video streaming route"""
    return Response(generate_frames(),
                   mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/api/stats')
def get_stats():
    """API endpoint to get today's statistics"""
    try:
        stats = db.get_today_stats()
        return jsonify(stats)
    except Exception as e:
        print(f"❌ Error getting stats: {e}")
        return jsonify({
            'total': 0,
            'allowed': 0,
            'defaulters': 0,
            'compliance_rate': 0
        })

@app.route('/api/violations')
def get_violations():
    """API endpoint to get recent violations"""
    try:
        violations = db.get_recent_violations(limit=10)
        return jsonify(violations)
    except Exception as e:
        print(f"❌ Error getting violations: {e}")
        return jsonify([])

@app.route('/violations')
def violations_page():
    """Violations history page"""
    try:
        violations = db.get_recent_violations(limit=50)
        return render_template('violations.html', violations=violations)
    except Exception as e:
        print(f"❌ Error loading violations page: {e}")
        return render_template('violations.html', violations=[])

@app.route('/employees')
def employees_page():
    """Employee management page"""
    try:
        employees = qr_db.get_all_employees()
        return render_template('employees.html', employees=employees)
    except Exception as e:
        print(f"❌ Error loading employees page: {e}")
        return render_template('employees.html', employees=[])

@app.route('/register_employee')
def register_employee_page():
    """Employee registration page"""
    return render_template('register_employee.html')

@app.route('/api/register_employee', methods=['POST'])
def register_employee():
    """API endpoint to register new employee"""
    try:
        data = request.get_json()
        
        if not data.get('emp_code') or not data.get('name'):
            return jsonify({'success': False, 'message': 'Employee code and name are required'}), 400
        
        qr_path, qr_data = qr_generator.generate_qr(data)
        
        if not qr_path:
            return jsonify({'success': False, 'message': 'Failed to generate QR code'}), 500
        
        data['qr_path'] = qr_path
        data['qr_data'] = qr_data
        employee_id = qr_db.add_employee(data)
        
        if employee_id:
            return jsonify({
                'success': True,
                'message': 'Employee registered successfully',
                'employee_id': employee_id,
                'qr_code_path': qr_path
            })
        else:
            return jsonify({'success': False, 'message': 'Employee code already exists'}), 400
            
    except Exception as e:
        print(f"❌ Error registering employee: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/employees')
def get_employees():
    """API endpoint to get all employees"""
    try:
        employees = qr_db.get_all_employees()
        return jsonify(employees)
    except Exception as e:
        print(f"❌ Error getting employees: {e}")
        return jsonify([])

@app.route('/api/employee_scans')
def get_employee_scans():
    """API endpoint to get recent employee scans"""
    try:
        scans = qr_db.get_recent_scans(limit=50)
        return jsonify(scans)
    except Exception as e:
        print(f"❌ Error getting employee scans: {e}")
        return jsonify([])

@app.route('/employee_scans')
def employee_scans_page():
    """Employee scans history page"""
    try:
        scans = qr_db.get_recent_scans(limit=100)
        return render_template('employee_scans.html', scans=scans)
    except Exception as e:
        print(f"❌ Error loading employee scans page: {e}")
        return render_template('employee_scans.html', scans=[])

@app.route('/download_qr/<emp_code>')
def download_qr(emp_code):
    """Download QR code for employee"""
    try:
        qr_path = f'static/qr_codes/QR_{emp_code}.png'
        if os.path.exists(qr_path):
            return send_file(qr_path, as_attachment=True, download_name=f'QR_{emp_code}.png')
        else:
            return "QR code not found", 404
    except Exception as e:
        print(f"❌ Error downloading QR: {e}")
        return "Error downloading QR code", 500

@app.route('/health')
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'running',
        'camera': 'connected' if camera and camera.isOpened() else 'disconnected',
        'database': 'connected',
        'model': 'loaded',
        'qr_system': 'active'
    })

@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors"""
    return jsonify({'error': 'Not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors"""
    return jsonify({'error': 'Internal server error'}), 500

def cleanup():
    """Cleanup function to release camera on shutdown"""
    global camera
    if camera is not None:
        camera.release()
        print("✅ Camera released")

import atexit
atexit.register(cleanup)

if __name__ == '__main__':
    print("\n" + "="*50)
    print("🚀 Starting DCDD System with QR Code Support...")
    print("="*50)
    print("\n📹 Initializing camera...")
    print("🤖 AI Model: Ready")
    print("💾 Database: Ready")
    print("🔲 QR System: Active")
    print("\n🌐 Dashboard will be available at:")
    print("   👉 http://127.0.0.1:5000")
    print("   👉 http://localhost:5000")
    print("\n📋 New Features:")
    print("   • Employee Registration")
    print("   • QR Code Generation")
    print("   • QR Code Scanning")
    print("   • Employee Tracking")
    print("\n⚠️  Press Ctrl+C to stop the server")
    print("="*50 + "\n")
    
    try:
        app.run(
            host='0.0.0.0',
            port=5000,
            debug=True,
            threaded=True,
            use_reloader=False
        )
    except KeyboardInterrupt:
        print("\n\n✅ Server stopped gracefully")
        cleanup()