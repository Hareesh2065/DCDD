import qrcode
import json
import os

class QRCodeGenerator:
    
    def __init__(self, output_folder='static/qr_codes'):
        self.output_folder = output_folder
        os.makedirs(output_folder, exist_ok=True)
        print(f"✅ QR codes will be saved to: {output_folder}")
    
    def generate_qr(self, employee_data):
        """
        Generate QR code for employee
        
        Args:
            employee_data: dict with employee details
            
        Returns:
            tuple: (filepath, qr_data_string)
        """
        try:
            qr_data = {
                'emp_code': employee_data['emp_code'],
                'name': employee_data['name'],
                'department': employee_data.get('department', ''),
                'designation': employee_data.get('designation', '')
            }
            
            qr_string = json.dumps(qr_data)
            
            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_H,
                box_size=10,
                border=4,
            )
            
            qr.add_data(qr_string)
            qr.make(fit=True)
            
            img = qr.make_image(fill_color="black", back_color="white")
            
            filename = f"QR_{employee_data['emp_code']}.png"
            filepath = os.path.join(self.output_folder, filename)
            img.save(filepath)
            
            print(f"✅ QR code generated: {filepath}")
            return filepath, qr_string
            
        except Exception as e:
            print(f"❌ Error generating QR code: {e}")
            return None, None
    
    def generate_multiple_qr(self, employees_list):
        """Generate QR codes for multiple employees"""
        generated = []
        
        for emp in employees_list:
            filepath, qr_data = self.generate_qr(emp)
            if filepath:
                generated.append({
                    'emp_code': emp['emp_code'],
                    'qr_path': filepath,
                    'qr_data': qr_data
                })
        
        print(f"✅ Generated {len(generated)} QR codes")
        return generated


if __name__ == "__main__":
    print("Testing QR Code Generator...")
    
    generator = QRCodeGenerator()
    
    test_employee = {
        'emp_code': 'EMP001',
        'name': 'John Doe',
        'department': 'Production',
        'designation': 'Worker'
    }
    
    filepath, qr_data = generator.generate_qr(test_employee)
    
    if filepath:
        print(f"✅ QR code saved at: {filepath}")
        print(f"✅ QR data: {qr_data}")
        print("\nYou can scan this QR code with your phone to test!")
    
    print("\n✅ QR Generator test completed!")