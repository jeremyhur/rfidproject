import serial
import time
import threading
from flask import Flask, render_template, request, jsonify, session, redirect, url_for
import json
import os
from datetime import datetime, timedelta
import google.generativeai as genai
import threading

app = Flask(__name__)
app.secret_key = 'rfid-web-access-2024-secure-key-xyz789'  # Secret key for session security

# --- CONFIGURATION ---
# !!! REPLACE THIS with your Arduino's port name !!!
PORT_NAME = "/dev/cu.usbmodem1101" 
BAUD_RATE = 9600

# This is your "master" UID from before
MASTER_CARD_UID = "04 88 D5 72 6B 1C 90"  # Change this to your card's UID

# Gemini API Configuration
# Get API key from environment variable or use fallback
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')
if not GEMINI_API_KEY:
    print("Warning: GEMINI_API_KEY environment variable not set. Gemini features will not work.")
    GEMINI_API_KEY = "YOUR_GEMINI_API_KEY_HERE"  # Fallback placeholder

genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel('gemini-2.0-flash')

# Global variables for RFID communication
ser = None
rfid_thread = None
access_granted = False
access_denied = False
last_scan_time = None
last_denied_time = None
session_timeout = 30 * 60  # 30 minutes in seconds

# Thread lock for synchronization
rfid_lock = threading.Lock()

# Shared state object for better synchronization
class RFIDState:
    def __init__(self):
        self.access_granted = False
        self.access_denied = False
        self.last_scan_time = None
        self.last_denied_time = None
        self.lock = threading.Lock()
    
    def set_access_granted(self, granted, scan_time):
        with self.lock:
            self.access_granted = granted
            self.last_scan_time = scan_time
            print(f"RFIDState: access_granted set to {granted}, last_scan_time set to {scan_time}")
    
    def get_state(self):
        with self.lock:
            return {
                'access_granted': self.access_granted,
                'access_denied': self.access_denied,
                'last_scan_time': self.last_scan_time,
                'last_denied_time': self.last_denied_time
            }

# Create global state object
rfid_state = RFIDState()

def init_serial():
    """Initialize serial connection to Arduino"""
    global ser
    try:
        ser = serial.Serial(PORT_NAME, BAUD_RATE, timeout=1)
        print(f"Connected to Arduino on {PORT_NAME}")
        return True
    except Exception as e:
        print(f"Error connecting to Arduino: {e}")
        return False

def generate_quote():
    """Generate a random Pokemon."""
    try:
        # Check if API key is properly configured
        if GEMINI_API_KEY == "YOUR_GEMINI_API_KEY_HERE":
            print("Gemini API key not configured, using fallback quote")
            return "Stay positive! \nKeep going!"
        
        prompt = """Generate a random Pokemon. Only the name of the Pokemon, no other text."""
        
        response = model.generate_content(prompt)
        quote = response.text.strip()
        
        # Ensure the quote fits on 16x2 LCD (32 characters max per line)
        lines = quote.split('\n')
        if len(lines) > 2:
            lines = lines[:2]
        
        # Truncate lines if they're too long
        for i, line in enumerate(lines):
            if len(line) > 16:
                lines[i] = line[:16]
        
        return '\n'.join(lines)
    except Exception as e:
        print(f"Error generating quote with Gemini: {e}")
        return "Stay positive! \nKeep going!"

def send_to_lcd(text):
    """Send text to Arduino for LCD display"""
    global ser
    try:
        if ser and ser.is_open:
            # Small delay to avoid interfering with RFID communication
            time.sleep(0.2)
            # Send the text with a special command prefix to distinguish from RFID data
            lcd_command = f"{text}\n"
            ser.write(lcd_command.encode('utf-8'))
            print(f"Sent to LCD: {text}")
            return True
        else:
            print("Serial connection not available")
            return False
    except Exception as e:
        print(f"Error sending to LCD: {e}")
        return False

def rfid_scanner_thread():
    """Background thread that continuously monitors RFID scanner"""
    global access_granted, access_denied, last_scan_time, last_denied_time, ser
    
    while True:
        try:
            if ser and ser.in_waiting > 0:
                uid_from_arduino = ser.readline().decode('utf-8').rstrip()
                print(f"RFID scanned: '{uid_from_arduino}'")
                print(f"Expected UID: '{MASTER_CARD_UID.upper()}'")
                print(f"UIDs match: {uid_from_arduino == MASTER_CARD_UID.upper()}")
                
                # Only process if it looks like a UID (contains spaces and hex chars)
                # AND it's not a reply message we just sent
                # AND it's not a debug message
                if (' ' in uid_from_arduino and len(uid_from_arduino) > 10 and 
                    not uid_from_arduino.startswith('yay') and 
                    not uid_from_arduino.startswith('lol') and
                    not uid_from_arduino.startswith('Quote') and
                    not uid_from_arduino.startswith('Line') and
                    not uid_from_arduino.startswith('Lin')):
                    
                    # Clean up the UID (remove extra spaces, ensure uppercase)
                    clean_uid = ' '.join(uid_from_arduino.split()).upper()
                    expected_uid = MASTER_CARD_UID.upper()
                    
                    print(f"Clean UID: '{clean_uid}'")
                    print(f"Expected: '{expected_uid}'")
                    print(f"Match: {clean_uid == expected_uid}")
                    
                    if clean_uid == expected_uid:
                        print("yay!!!!!")
                        scan_time = datetime.now()
                        rfid_state.set_access_granted(True, scan_time)
                        print(f"RFID thread: Current time: {datetime.now()}")
                        # Send confirmation back to Arduino
                        reply = "yay!!!!!!\n"
                        ser.write(reply.encode('utf-8'))
                        # Longer delay to prevent reading our own reply
                        time.sleep(0.5)
                        state = rfid_state.get_state()
                        print(f"RFID thread: After delay, access_granted is still {state['access_granted']}")
                    else:
                        print("lol sorry")
                        rfid_state.set_access_granted(False, None)
                        with rfid_state.lock:
                            rfid_state.access_denied = True
                            rfid_state.last_denied_time = datetime.now()
                        reply = "lol sorry!\n"
                        ser.write(reply.encode('utf-8'))
                else:
                    # Ignore non-UID data (like Arduino startup messages and our own replies)
                    print(f"Ignoring non-UID data: {uid_from_arduino}")
            
            # Check if session has expired
            state = rfid_state.get_state()
            if state['last_scan_time'] and datetime.now() - state['last_scan_time'] > timedelta(seconds=session_timeout):
                rfid_state.set_access_granted(False, None)
                print(f"Session expired - last_scan_time: {state['last_scan_time']}, timeout: {session_timeout} seconds")
            elif state['last_scan_time']:
                # Debug: show session status
                time_since_scan = datetime.now() - state['last_scan_time']
                print(f"Session active - time since scan: {time_since_scan.total_seconds():.1f}s, timeout: {session_timeout}s")
            
            # Auto-reset denied status after 3 seconds
            if state['access_denied'] and state['last_denied_time'] and datetime.now() - state['last_denied_time'] > timedelta(seconds=3):
                with rfid_state.lock:
                    rfid_state.access_denied = False
                print("Denied status reset - ready for new scan")
            
            time.sleep(0.1)
        except Exception as e:
            print(f"Error in RFID thread: {e}")
            time.sleep(1)

@app.route('/')
def index():
    """Main page - redirects to login if not authenticated"""
    state = rfid_state.get_state()
    if session.get('authenticated') and state['access_granted']:
        return render_template('protected.html')
    else:
        return render_template('login.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Login page - shows RFID scan instructions"""
    if request.method == 'POST':
        # Check if RFID access was granted
        state = rfid_state.get_state()
        print(f"POST /login: access_granted={state['access_granted']}")
        if state['access_granted']:
            session['authenticated'] = True
            session['login_time'] = datetime.now().isoformat()
            print(f"Session set: authenticated={session.get('authenticated')}")
            return jsonify({'success': True, 'message': 'yay!!!!!!'})
        else:
            return jsonify({'success': False, 'message': 'Please scan your RFID card'})
    
    return render_template('login.html')

@app.route('/check_access')
def check_access():
    """API endpoint to check if RFID access is granted"""
    # Add a small delay to ensure RFID thread has finished processing
    time.sleep(0.1)
    state = rfid_state.get_state()
    print(f"check_access: access_granted={state['access_granted']}, authenticated={session.get('authenticated', False)}")
    print(f"check_access: last_scan_time={state['last_scan_time']}")
    return jsonify({
        'access_granted': state['access_granted'],
        'access_denied': state['access_denied'],
        'authenticated': session.get('authenticated', False),
        'last_denied_time': state['last_denied_time'].isoformat() if state['last_denied_time'] else None
    })

@app.route('/generate_quote')
def generate_quote_endpoint():
    """Generate a random quote and display it on LCD"""
    state = rfid_state.get_state()
    if not session.get('authenticated') or not state['access_granted']:
        return jsonify({'success': False, 'message': 'Access denied'})
    
    try:
        # Generate the quote
        quote = generate_quote()
        
        # Send to LCD
        lcd_success = send_to_lcd(quote)
        
        return jsonify({
            'success': True,
            'quote': quote,
            'lcd_sent': lcd_success,
            'message': 'pokman generated and sent to LCD!' if lcd_success else 'pokman generated but LCD not available'
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error generating quote: {str(e)}'
        })

@app.route('/logout')
def logout():
    """Logout and clear session"""
    session.clear()
    # Reset RFID state to require new card scan
    rfid_state.set_access_granted(False, None)
    print("Logout: RFID state reset, new card scan required")
    return redirect(url_for('index'))

if __name__ == '__main__':
    print("Starting RFID Web Server...")
    
    if init_serial():
        rfid_thread = threading.Thread(target=rfid_scanner_thread, daemon=True)
        rfid_thread.start()
        print("RFID scanner thread started")
    else:
        print("Warning: Could not connect to Arduino. Web server will run without RFID functionality.")
    
    print("Web server starting on http://localhost:5001")
    app.run(debug=True, host='0.0.0.0', port=5001)