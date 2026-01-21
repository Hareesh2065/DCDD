import sqlite3
from datetime import datetime

class DCDDDatabase:
    
    def __init__(self, db_name='dcdd_system.db'):
        self.db_name = db_name
        self.initialize_db()
    
    def get_connection(self):
        return sqlite3.connect(self.db_name)
    
    def initialize_db(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS detections (
            detection_id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            person_detected BOOLEAN DEFAULT 0,
            helmet_detected BOOLEAN DEFAULT 0,
            vest_detected BOOLEAN DEFAULT 0,
            gloves_detected BOOLEAN DEFAULT 0,
            shoes_detected BOOLEAN DEFAULT 0,
            goggles_detected BOOLEAN DEFAULT 0,
            uniform_detected BOOLEAN DEFAULT 0,
            compliance_status VARCHAR(20) NOT NULL,
            missing_items TEXT,
            confidence_score FLOAT,
            image_path VARCHAR(255)
        )
        ''')
        
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS violations (
            violation_id INTEGER PRIMARY KEY AUTOINCREMENT,
            detection_id INTEGER,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            missing_items TEXT NOT NULL,
            severity VARCHAR(20) DEFAULT 'MEDIUM',
            image_path VARCHAR(255),
            notes TEXT,
            FOREIGN KEY (detection_id) REFERENCES detections(detection_id)
        )
        ''')
        
        conn.commit()
        conn.close()
        print("✅ Database initialized successfully!")
    
    def log_detection(self, detection_data):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
            INSERT INTO detections (
                person_detected, helmet_detected, vest_detected, 
                gloves_detected, shoes_detected, goggles_detected,
                uniform_detected, compliance_status, 
                missing_items, confidence_score, image_path
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                detection_data.get('person', False),
                detection_data.get('helmet', False),
                detection_data.get('vest', False),
                detection_data.get('gloves', False),
                detection_data.get('shoes', False),
                detection_data.get('goggles', False),
                detection_data.get('uniform', False),
                detection_data.get('status', 'UNKNOWN'),
                detection_data.get('missing_items', ''),
                detection_data.get('confidence', 0.0),
                detection_data.get('image_path', '')
            ))
            
            detection_id = cursor.lastrowid
            
            if detection_data.get('status') == 'DEFAULTER':
                cursor.execute('''
                INSERT INTO violations (
                    detection_id, missing_items, severity, image_path
                ) VALUES (?, ?, ?, ?)
                ''', (
                    detection_id,
                    detection_data.get('missing_items', ''),
                    detection_data.get('severity', 'MEDIUM'),
                    detection_data.get('image_path', '')
                ))
            
            conn.commit()
            return detection_id
            
        except Exception as e:
            print(f"❌ Error logging detection: {e}")
            conn.rollback()
            return None
        finally:
            conn.close()
    
    def get_recent_violations(self, limit=10):
        """Get recent violations from database"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
            SELECT violation_id, timestamp, missing_items, severity, image_path
            FROM violations
            ORDER BY timestamp DESC
            LIMIT ?
            ''', (limit,))
            
            violations = cursor.fetchall()
            
            return [
                {
                    'id': v[0],
                    'timestamp': v[1],
                    'missing_items': v[2],
                    'severity': v[3],
                    'image_path': v[4]
                }
                for v in violations
            ]
        except Exception as e:
            print(f"❌ Error fetching violations: {e}")
            return []
        finally:
            conn.close()
    
    def get_today_stats(self):
        """Get today's statistics"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
            SELECT 
                COUNT(*) as total,
                SUM(CASE WHEN compliance_status = 'ALLOWED' THEN 1 ELSE 0 END) as allowed,
                SUM(CASE WHEN compliance_status = 'DEFAULTER' THEN 1 ELSE 0 END) as defaulters
            FROM detections
            WHERE DATE(timestamp) = DATE('now')
            ''')
            
            result = cursor.fetchone()
            
            total = result[0] or 0
            allowed = result[1] or 0
            defaulters = result[2] or 0
            compliance_rate = (allowed / total * 100) if total > 0 else 0
            
            return {
                'total': total,
                'allowed': allowed,
                'defaulters': defaulters,
                'compliance_rate': round(compliance_rate, 2)
            }
        except Exception as e:
            print(f"❌ Error fetching stats: {e}")
            return {
                'total': 0,
                'allowed': 0,
                'defaulters': 0,
                'compliance_rate': 0
            }
        finally:
            conn.close()
    
    def get_all_detections(self, limit=100):
        """Get all detections for reporting"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
            SELECT * FROM detections
            ORDER BY timestamp DESC
            LIMIT ?
            ''', (limit,))
            
            return cursor.fetchall()
        except Exception as e:
            print(f"❌ Error fetching detections: {e}")
            return []
        finally:
            conn.close()


if __name__ == "__main__":
    print("Testing DCDD Database...")
    db = DCDDDatabase()
    
    
    test_data = {
        'person': True,
        'helmet': False,
        'vest': True,
        'gloves': False,
        'shoes': True,
        'goggles': True,
        'uniform': True,
        'status': 'DEFAULTER',
        'missing_items': 'helmet,gloves',
        'confidence': 0.85,
        'severity': 'HIGH'
    }
    
    detection_id = db.log_detection(test_data)
    print(f"✅ Test detection logged with ID: {detection_id}")
    
    stats = db.get_today_stats()
    print(f"✅ Today's stats: {stats}")
    
    violations = db.get_recent_violations(5)
    print(f"✅ Recent violations: {len(violations)} found")
    
    print("\n✅ Database test completed successfully!")