"""
List all available serial ports with detailed information
"""

import serial.tools.list_ports

print("=" * 60)
print("All Available Serial Ports")
print("=" * 60)
print()

ports = serial.tools.list_ports.comports()

if not ports:
    print("No serial ports found!")
    print("\nPossible reasons:")
    print("1. Arduino is not connected")
    print("2. Arduino drivers are not installed")
    print("3. Arduino is being used by another program")
else:
    print(f"Found {len(ports)} serial port(s):\n")
    
    for i, port in enumerate(ports, 1):
        print(f"Port {i}:")
        print(f"  Device: {port.device}")
        print(f"  Name: {port.name}")
        print(f"  Description: {port.description}")
        print(f"  Hardware ID: {port.hwid}")
        print(f"  VID: {port.vid} (0x{port.vid:04x})" if port.vid else "  VID: None")
        print(f"  PID: {port.pid} (0x{port.pid:04x})" if port.pid else "  PID: None")
        print(f"  Serial Number: {port.serial_number}")
        print(f"  Location: {port.location}")
        print(f"  Manufacturer: {port.manufacturer}")
        print(f"  Product: {port.product}")
        print(f"  Interface: {port.interface}")
        print("-" * 60)

print("\nArduino Uno typically has:")
print("  VID: 0x2341 (Arduino SA) or 0x1A86 (CH340 chip)")
print("  Description contains: 'Arduino', 'CH340', or 'USB Serial'")
