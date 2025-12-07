"""
Arduino Serial Monitor Script
This script identifies Arduino Uno devices and monitors their serial output.
"""

import serial
import serial.tools.list_ports
import time
import sys


def find_arduino():
    """
    Find Arduino Uno connected to the system.
    Returns the port name if found, None otherwise.
    """
    print("Searching for Arduino devices...\n")
    
    arduino_ports = []
    ports = serial.tools.list_ports.comports()
    
    for port in ports:
        print(f"Found device: {port.device}")
        print(f"  Description: {port.description}")
        print(f"  Manufacturer: {port.manufacturer}")
        print(f"  VID:PID: {port.vid}:{port.pid}")
        print(f"  Serial Number: {port.serial_number}")
        print("-" * 50)
        
        # Arduino Uno typically has VID 0x2341 (Arduino) or 0x1A86 (CH340 chip)
        # Common Arduino Uno identifiers
        # Added 0x10C4 for CP210x USB-to-UART bridge (Silicon Labs)
        if port.vid in [0x2341, 0x1A86, 0x0403, 0x10C4] or \
           'Arduino' in port.description or \
           'CH340' in port.description or \
           'USB Serial' in port.description or \
           'CP210x' in port.description or \
           'UART Bridge' in port.description:
            arduino_ports.append(port)
    
    if not arduino_ports:
        print("\nNo Arduino devices found.")
        return None
    
    print(f"\nFound {len(arduino_ports)} potential Arduino device(s).")
    
    if len(arduino_ports) == 1:
        return arduino_ports[0].device
    else:
        # Multiple devices found, let user choose
        print("\nMultiple devices found. Please select one:")
        for idx, port in enumerate(arduino_ports):
            print(f"{idx + 1}. {port.device} - {port.description}")
        
        try:
            choice = int(input("\nEnter the number of your Arduino: ")) - 1
            if 0 <= choice < len(arduino_ports):
                return arduino_ports[choice].device
            else:
                print("Invalid choice.")
                return None
        except ValueError:
            print("Invalid input.")
            return None


def monitor_serial(port, baudrate=9600, timeout=1):
    """
    Monitor serial output from Arduino.
    
    Args:
        port: Serial port name (e.g., 'COM3')
        baudrate: Communication speed (default: 9600)
        timeout: Read timeout in seconds
    """
    try:
        print(f"\nConnecting to {port} at {baudrate} baud...")
        ser = serial.Serial(port, baudrate, timeout=timeout)
        
        # Wait for Arduino to reset (happens on serial connection)
        time.sleep(2)
        
        print(f"Connected successfully!")
        print(f"Monitoring serial output (Press Ctrl+C to stop)...\n")
        print("=" * 50)
        
        while True:
            if ser.in_waiting > 0:
                try:
                    line = ser.readline().decode('utf-8', errors='ignore').rstrip()
                    if line:
                        timestamp = time.strftime("%H:%M:%S")
                        print(f"[{timestamp}] {line}")
                except UnicodeDecodeError:
                    # Handle binary data
                    raw_data = ser.readline()
                    print(f"[Binary] {raw_data.hex()}")
            
            time.sleep(0.01)  # Small delay to prevent CPU overuse
            
    except serial.SerialException as e:
        print(f"\nError opening serial port: {e}")
        print("Make sure the Arduino is connected and not in use by another program.")
    except KeyboardInterrupt:
        print("\n\nMonitoring stopped by user.")
    finally:
        if 'ser' in locals() and ser.is_open:
            ser.close()
            print("Serial port closed.")


def main():
    """Main function to run the Arduino monitor."""
    print("=" * 50)
    print("Arduino Uno Serial Monitor")
    print("=" * 50)
    print()
    
    # Find Arduino
    arduino_port = find_arduino()
    
    if not arduino_port:
        print("\nPlease connect your Arduino Uno and try again.")
        sys.exit(1)
    
    print(f"\nArduino found on port: {arduino_port}")
    
    # Ask for baudrate
    print("\nCommon baudrates: 9600 (default), 115200, 57600, 38400, 19200")
    baudrate_input = input("Enter baudrate (press Enter for 9600): ").strip()
    
    try:
        baudrate = int(baudrate_input) if baudrate_input else 9600
    except ValueError:
        print("Invalid baudrate, using 9600.")
        baudrate = 9600
    
    # Monitor serial output
    monitor_serial(arduino_port, baudrate)


if __name__ == "__main__":
    main()
