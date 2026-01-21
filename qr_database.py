import sqlite3
from datetime import datetime
import json

class QRDatabase:
    """Database handler for employee QR system"""
    
    def __init__(self, db_name='dcdd_system.db'):
        self.db_name = db_name
        self.initialize_tables()
    
    def get_connection(self):
        return sqlite3.connect(self.db_name)
    
    def initialize_tables(self):
        """Create employee tables"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS employees (
            employee_id INTEGER PRIMARY KEY AUTOINCREMENT,
            emp_code VARCHAR(50) UNIQUE NOT NULL,
            name VARCHAR(100) NOT NULL,
            department VARCHAR(50),
            designation VARCHAR(50),
            phone VARCHAR(20),
            email VARCHAR(100),
            qr_code_data TEXT,
            qr_image_path VARCHAR(255),
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            last_scan DATETIME,
            status VARCHAR(20) DEFAULT 'ACTIVE'
        )
        ''')
        
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS employee_scans (
            scan_id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id INTEGER,
            emp_code VARCHAR(50),
            emp_name VARCHAR(100),
            scan_time DATETIME DEFAULT CURRENT_TIMESTAMP,
            ppe_status VARCHAR(20),
            missing_ppe TEXT,
            FOREIGN KEY (employee_id) REFERENCES employees(employee_id)
        )
        ''')
        
        conn.commit()
        conn.close()
        print("✅ Employee QR tables created successfully!")
    
    def add_employee(self, employee_data):
        """Add new employee to database"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
            INSERT INTO employees (
                emp_code, name, department, designation, 
                phone, email, qr_code_data, qr_image_path
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                employee_data['emp_code'],
                employee_data['name'],
                employee_data.get('department', ''),
                employee_data.get('designation', ''),
                employee_data.get('phone', ''),
                employee_data.get('email', ''),
                employee_data.get('qr_data', ''),
                employee_data.get('qr_path', '')
            ))
            
            employee_id = cursor.lastrowid
            conn.commit()
            print(f"✅ Employee {employee_data['name']} added with ID: {employee_id}")
            return employee_id
            
        except sqlite3.IntegrityError:
            print(f"❌ Employee code {employee_data['emp_code']} already exists!")
            return None
        except Exception as e:
            print(f"❌ Error adding employee: {e}")
            return None
        finally:
            conn.close()
    
    def get_employee_by_code(self, emp_code):
        """Get employee details by employee code"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
            SELECT employee_id, emp_code, name, department, designation, phone, email, status
            FROM employees WHERE emp_code = ?
            ''', (emp_code,))
            
            employee = cursor.fetchone()
            
            if employee:
                return {
                    'employee_id': employee[0],
                    'emp_code': employee[1],
                    'name': employee[2],
                    'department': employee[3],
                    'designation': employee[4],
                    'phone': employee[5],
                    'email': employee[6],
                    'status': employee[7]
                }
            return None
            
        except Exception as e:
            print(f"❌ Error fetching employee: {e}")
            return None
        finally:
            conn.close()
    
    def log_employee_scan(self, emp_code, emp_name, ppe_status, missing_ppe=''):
        """Log employee entry with PPE status"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('SELECT employee_id FROM employees WHERE emp_code = ?', (emp_code,))
            result = cursor.fetchone()
            
            employee_id = result[0] if result else None
            
            cursor.execute('''
            INSERT INTO employee_scans (
                employee_id, emp_code, emp_name, ppe_status, missing_ppe
            ) VALUES (?, ?, ?, ?, ?)
            ''', (employee_id, emp_code, emp_name, ppe_status, missing_ppe))
            
            if employee_id:
                cursor.execute('''
                UPDATE employees SET last_scan = ? WHERE employee_id = ?
                ''', (datetime.now(), employee_id))
            
            conn.commit()
            scan_id = cursor.lastrowid
            print(f"✅ Scan logged for employee {emp_code}")
            return scan_id
            
        except Exception as e:
            print(f"❌ Error logging scan: {e}")
            return None
        finally:
            conn.close()
    
    def get_all_employees(self):
        """Get list of all employees"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
            SELECT emp_code, name, department, designation, status, created_at, last_scan 
            FROM employees ORDER BY created_at DESC
            ''')
            employees = cursor.fetchall()
            
            return [
                {
                    'emp_code': emp[0],
                    'name': emp[1],
                    'department': emp[2],
                    'designation': emp[3],
                    'status': emp[4],
                    'created_at': emp[5],
                    'last_scan': emp[6] or 'Never'
                }
                for emp in employees
            ]
        except Exception as e:
            print(f"❌ Error fetching employees: {e}")
            return []
        finally:
            conn.close()
    
    def get_recent_scans(self, limit=50):
        """Get recent employee scans"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
            SELECT 
                scan_id, emp_code, emp_name, scan_time, ppe_status, missing_ppe
            FROM employee_scans
            ORDER BY scan_time DESC
            LIMIT ?
            ''', (limit,))
            
            scans = cursor.fetchall()
            
            return [
                {
                    'scan_id': scan[0],
                    'emp_code': scan[1],
                    'name': scan[2],
                    'scan_time': scan[3],
                    'ppe_status': scan[4],
                    'missing_ppe': scan[5]
                }
                for scan in scans
            ]
        except Exception as e:
            print(f"❌ Error fetching scans: {e}")
            return []
        finally:
            conn.close()



if __name__ == "__main__":
    print("Testing QR Database...")
    db = QRDatabase()
    
    test_employee = {
        'emp_code': 'EMP001',
        'name': 'John Doe',
        'department': 'Production',
        'designation': 'Worker',
        'phone': '9876543210',
        'email': 'john@example.com'
    }
    
    emp_id = db.add_employee(test_employee)
    
    if emp_id:
        employee = db.get_employee_by_code('EMP001')
        print(f"✅ Fetched employee: {employee}")
        
        db.log_employee_scan('EMP001', 'John Doe', 'ALLOWED', '')
        
    print("\n✅ QR Database test completed!")