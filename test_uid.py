#!/usr/bin/env python3
"""
Simple test script to see what UID the Arduino is sending
"""
import serial
import time

PORT_NAME = "/dev/cu.usbmodem101"
BAUD_RATE = 9600

def test_arduino_uid():
    try:
        ser = serial.Serial(PORT_NAME, BAUD_RATE, timeout=1)
        print("Connected to Arduino. Scan your card now...")
        print("(Press Ctrl+C to stop)")
        print("Expected UID: '04 88 D5 72 6B 1C 90'")
        print("---")
        
        while True:
            if ser.in_waiting > 0:
                uid = ser.readline().decode('utf-8').rstrip()
                print(f"Received UID: '{uid}'")
                print(f"UID length: {len(uid)}")
                print(f"Expected: '04 88 D5 72 6B 1C 90'")
                print(f"Match: {uid == '04 88 D5 72 6B 1C 90'}")
                print("---")
            time.sleep(0.1)
            
    except KeyboardInterrupt:
        print("Stopped.")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        if 'ser' in locals():
            ser.close()

if __name__ == "__main__":
    test_arduino_uid()

