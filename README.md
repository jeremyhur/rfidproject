## Setup Instructions

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Arduino Connection

Edit `web_server.py` and update these settings:

```python
# Replace with your Arduino's port name
PORT_NAME = "/dev/cu.usbmodem101" 

# Replace with your master card's UID
MASTER_CARD_UID = "CB AD DA 2F"
```

### 3. Run the Web Server

```bash
python web_server.py
```

The server will start on `http://localhost:5001`

## How It Works

1. **RFID Scanning**: The Arduino continuously scans for RFID cards
2. **Authentication**: When a card is detected, the system checks if it matches the authorized UID
3. **Web Access**: If authorized, the user gains access to the protected webpage
4. **Session Management**: The session automatically expires after 30 minutes of inactivity
5. **Real-time Monitoring**: The system continuously monitors the RFID connection

## File Structure

```
rfidarduino/
├── scanner.py          # Original RFID scanner (standalone)
├── web_server.py       # Flask web server with RFID integration
├── requirements.txt    # Python dependencies
├── templates/
│   ├── login.html      # Login page with RFID scan interface
│   └── protected.html  # Protected content page
└── README.md          # This file
```

## Security Features

- **RFID-only Access**: No password-based authentication
- **Session Timeout**: Automatic logout after 30 minutes
- **Real-time Validation**: Continuous RFID monitoring
- **Secure Sessions**: Flask session management

## Troubleshooting

### Arduino Connection Issues
- Make sure your Arduino is connected via USB
- Check the port name in `web_server.py` matches your system
- Ensure the Arduino is running the RFID scanner code

### Web Server Issues
- Make sure port 5000 is available
- Check that all dependencies are installed
- Verify the Arduino connection is working

### RFID Card Issues
- Ensure your card UID matches the `MASTER_CARD_UID` setting
- Try scanning the card multiple times
- Check that the Arduino is receiving the card data

## Customization

### Adding More Authorized Cards
Edit the authentication logic in `web_server.py`:

```python
# Add multiple authorized UIDs
AUTHORIZED_CARDS = ["CB AD DA 2F", "AN OTHER UID", "AN OTHER UID2"]

# Update the authentication check
if uid_from_arduino in [card.upper() for card in AUTHORIZED_CARDS]:
    # Grant access
```

### Changing Session Timeout
Modify the timeout in `web_server.py`:

```python
session_timeout = 60 * 60  # 1 hour in seconds
```

### Customizing the Web Interface
Edit the HTML templates in the `templates/` directory to match your design preferences.

## License

This project is open source and available under the MIT License.
# rfidproject
