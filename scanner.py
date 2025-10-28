import serial
import time

# --- CONFIGURATION ---
# !!! REPLACE THIS with your Arduino's port name !!!
PORT_NAME = "/dev/cu.usbmodem101" 
BAUD_RATE = 9600

# This is your "master" UID from before
MASTER_CARD_UID = "CB AD DA 2F" # Change this to your card's UID

def run_scanner():
    print("Connecting to Arduino...")
    try:
        # Open the serial port
        # timeout=1 means it will wait 1 second for data, then loop
        ser = serial.Serial(PORT_NAME, BAUD_RATE, timeout=1)
        time.sleep(2) # Wait for the connection to establish
        ser.flush()
        print(f"Connected on {PORT_NAME}. Waiting for card scan...")

        while True:
            # Check if the Arduino has sent a line of text
            if ser.in_waiting > 0:
                
                # Read the line, decode it from bytes to a string,
                # and strip any whitespace
                uid_from_arduino = ser.readline().decode('utf-8').rstrip()
                
                print(f"--- CARD SCANNED ---")
                print(f"Received UID: {uid_from_arduino}")

                # --- This is where YOU add your logic! ---
                if uid_from_arduino == MASTER_CARD_UID.upper():
                    print("UID MATCHED! Access Granted.")
                    # Send a reply back to the Arduino
                    reply = "Welcome, Jeremy!\n"
                
                else:
                    print("Unknown card. Access Denied.")
                    reply = ":sob:\n"

                # -------------------------------------------
                
                print(f"Sending reply: {reply.strip()}")
                ser.write(reply.encode('utf-8')) # Send the reply
            
            # (Loop continues)

    except serial.SerialException as e:
        print(f"Error: {e}")
        print(f"Could not open port {PORT_NAME}.")
        print("Is the Arduino plugged in? Is the port name correct?")
    except KeyboardInterrupt:
        print("\nStopping scanner.")
        ser.close()

if __name__ == "__main__":
    run_scanner()