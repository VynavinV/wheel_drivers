"""
Arduino Steering Wheel Web Monitor
Web UI for monitoring DIY Logitech PS2 steering wheel via Arduino
"""

import serial
import serial.tools.list_ports
import time
import threading
from flask import Flask, render_template, jsonify, request
from datetime import datetime
import vgamepad as vg

app = Flask(__name__)

# Global variables for serial communication
serial_connection = None
serial_data = []
max_data_points = 100
is_monitoring = False
current_port = None
current_baudrate = 9600

# Xbox 360 controller emulation
gamepad = None
gamepad_enabled = False


def find_arduino_devices():
    """
    Find all potential Arduino/steering wheel devices.
    Returns list of device information.
    """
    devices = []
    ports = serial.tools.list_ports.comports()
    
    for port in ports:
        device_info = {
            'port': port.device,
            'description': port.description or 'Unknown',
            'manufacturer': port.manufacturer or 'Unknown',
            'vid': f"0x{port.vid:04X}" if port.vid else 'N/A',
            'pid': f"0x{port.pid:04X}" if port.pid else 'N/A',
            'serial_number': port.serial_number or 'N/A',
            'is_arduino': False
        }
        
        # Check if it's likely an Arduino/USB serial device
        if port.vid in [0x2341, 0x1A86, 0x0403, 0x10C4] or \
           'Arduino' in port.description or \
           'CH340' in port.description or \
           'USB Serial' in port.description or \
           'CP210x' in port.description or \
           'UART Bridge' in port.description:
            device_info['is_arduino'] = True
        
        devices.append(device_info)
    
    return devices


def read_serial_data():
    """
    Background thread to read serial data continuously.
    """
    global serial_connection, serial_data, is_monitoring, gamepad, gamepad_enabled
    
    while is_monitoring:
        if serial_connection and serial_connection.is_open:
            try:
                if serial_connection.in_waiting > 0:
                    line = serial_connection.readline().decode('utf-8', errors='ignore').rstrip()
                    if line:
                        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                        data_entry = {
                            'timestamp': timestamp,
                            'data': line
                        }
                        serial_data.append(data_entry)
                        
                        # Keep only last max_data_points entries
                        if len(serial_data) > max_data_points:
                            serial_data.pop(0)
                        
                        # Update gamepad if enabled
                        if gamepad_enabled and gamepad:
                            update_gamepad(line)
                
                time.sleep(0.01)  # Small delay to prevent CPU overuse
            except Exception as e:
                print(f"Error reading serial data: {e}")
                time.sleep(0.1)
        else:
            time.sleep(0.1)


def update_gamepad(data_line):
    """
    Update Xbox 360 controller state based on serial data.
    Format: wheelPos, brake, accel
    """
    global gamepad
    
    try:
        # Parse CSV format
        values = data_line.split(',')
        if len(values) != 3:
            return
        
        wheel_raw = int(values[0].strip())
        brake_raw = int(values[1].strip())
        accel_raw = int(values[2].strip())
        
        # Map wheel position to X-axis (-32768 to 32767) - INVERTED
        # Raw range: 67 (left) to 800 (right), center at 240
        MIN_WHEEL = 67
        MAX_WHEEL = 800
        CENTER_WHEEL = 240
        
        if wheel_raw < CENTER_WHEEL:
            # Left side: map 67-240 to 32767 to 0 (inverted)
            x_axis = int(32767 - ((wheel_raw - MIN_WHEEL) / (CENTER_WHEEL - MIN_WHEEL)) * 32767)
        else:
            # Right side: map 240-800 to 0 to -32768 (inverted)
            x_axis = int(-((wheel_raw - CENTER_WHEEL) / (MAX_WHEEL - CENTER_WHEEL)) * 32768)
        
        # Clamp to valid range
        x_axis = max(-32768, min(32767, x_axis))
        
        # Accelerator mapping: 100 (min) to 370 (max)
        MIN_ACCEL = 100
        MAX_ACCEL = 370
        
        accel_mapped = 0
        if accel_raw > MIN_ACCEL:
            accel_value = min(accel_raw, MAX_ACCEL)
            accel_mapped = ((accel_value - MIN_ACCEL) / (MAX_ACCEL - MIN_ACCEL)) * 255
        
        # Brake mapping: triggers above 160, full send above 200
        MIN_BRAKE = 160
        FULL_BRAKE = 200
        
        brake_mapped = 0
        if brake_raw > MIN_BRAKE:
            if brake_raw >= FULL_BRAKE:
                # Full brake - ignore accelerator
                brake_mapped = 255
                accel_mapped = 0
            else:
                # Partial brake (160-200 range)
                brake_mapped = ((brake_raw - MIN_BRAKE) / (FULL_BRAKE - MIN_BRAKE)) * 255
        
        # Clamp values
        brake_trigger = int(max(0, min(255, brake_mapped)))
        accel_trigger = int(max(0, min(255, accel_mapped)))
        
        # Update gamepad
        gamepad.left_joystick(x_value=x_axis, y_value=0)
        gamepad.left_trigger(value=brake_trigger)
        gamepad.right_trigger(value=accel_trigger)
        gamepad.update()
        
    except Exception as e:
        print(f"Error updating gamepad: {e}")


@app.route('/')
def index():
    """Render the main web interface."""
    return render_template('index.html')


@app.route('/api/devices')
def get_devices():
    """Get list of available COM ports."""
    devices = find_arduino_devices()
    return jsonify({
        'devices': devices,
        'current_port': current_port,
        'is_monitoring': is_monitoring
    })


@app.route('/api/connect', methods=['POST'])
def connect():
    """Connect to a specific COM port."""
    global serial_connection, is_monitoring, current_port, current_baudrate, serial_data, gamepad, gamepad_enabled
    
    data = request.json
    port = data.get('port')
    baudrate = data.get('baudrate', 9600)
    enable_gamepad = data.get('enable_gamepad', True)
    
    # Disconnect if already connected
    if serial_connection and serial_connection.is_open:
        is_monitoring = False
        time.sleep(0.2)  # Wait for thread to finish
        serial_connection.close()
    
    try:
        serial_connection = serial.Serial(port, baudrate, timeout=1)
        time.sleep(2)  # Wait for Arduino to reset
        
        current_port = port
        current_baudrate = baudrate
        serial_data = []  # Clear old data
        
        # Initialize gamepad if requested
        if enable_gamepad:
            try:
                gamepad = vg.VX360Gamepad()
                gamepad_enabled = True
                print("Xbox 360 controller emulation enabled")
            except Exception as e:
                print(f"Warning: Could not enable gamepad emulation: {e}")
                gamepad_enabled = False
        else:
            gamepad_enabled = False
        
        # Start monitoring thread
        is_monitoring = True
        monitor_thread = threading.Thread(target=read_serial_data, daemon=True)
        monitor_thread.start()
        
        gamepad_status = " with Xbox 360 controller" if gamepad_enabled else ""
        return jsonify({'success': True, 'message': f'Connected to {port} at {baudrate} baud{gamepad_status}', 'gamepad_enabled': gamepad_enabled})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e), 'gamepad_enabled': False})


@app.route('/api/disconnect', methods=['POST'])
def disconnect():
    """Disconnect from current COM port."""
    global serial_connection, is_monitoring, current_port, gamepad, gamepad_enabled
    
    if serial_connection and serial_connection.is_open:
        is_monitoring = False
        time.sleep(0.2)  # Wait for thread to finish
        serial_connection.close()
        current_port = None
        
        # Reset gamepad
        if gamepad:
            try:
                gamepad.reset()
                gamepad = None
            except:
                pass
        gamepad_enabled = False
        
        return jsonify({'success': True, 'message': 'Disconnected'})
    
    return jsonify({'success': False, 'message': 'Not connected'})


@app.route('/api/data')
def get_data():
    """Get latest serial data."""
    return jsonify({
        'data': serial_data,
        'is_monitoring': is_monitoring,
        'port': current_port,
        'baudrate': current_baudrate,
        'gamepad_enabled': gamepad_enabled
    })


@app.route('/api/clear', methods=['POST'])
def clear_data():
    """Clear serial data buffer."""
    global serial_data
    serial_data = []
    return jsonify({'success': True, 'message': 'Data cleared'})


@app.route('/api/vibration', methods=['POST'])
def set_vibration():
    """Send vibration command to Arduino."""
    global serial_connection
    
    if not serial_connection or not serial_connection.is_open:
        return jsonify({'success': False, 'message': 'Not connected'})
    
    data = request.json
    command = data.get('command', '')
    value = data.get('value', 0)
    
    # Validate command
    if command not in ['V', 'F', 'E']:
        return jsonify({'success': False, 'message': 'Invalid command'})
    
    # Validate value ranges
    if command == 'V':
        value = max(0, min(255, value))
    elif command == 'F':
        value = max(5, min(50, value))
    elif command == 'E':
        value = 1 if value else 0
    
    try:
        # Send command to Arduino (format: V80, F15, E1, etc.)
        cmd_string = f"{command}{value}\n"
        serial_connection.write(cmd_string.encode('utf-8'))
        return jsonify({'success': True, 'message': f'Sent: {command}{value}'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})


if __name__ == '__main__':
    print("=" * 60)
    print("DIY Steering Wheel Monitor - Web Interface")
    print("=" * 60)
    print("\nStarting web server...")
    print("Open your browser and navigate to: http://localhost:5000")
    print("\nPress Ctrl+C to stop the server.")
    print("=" * 60)
    
    app.run(debug=True, host='0.0.0.0', port=5000, use_reloader=False)
