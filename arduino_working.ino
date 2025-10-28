// Include ALL the libraries
#include <Wire.h>
#include <LiquidCrystal_I2C.h>
#include <SPI.h>
#include <MFRC522.h>

// --- LCD Setup ---
LiquidCrystal_I2C lcd(0x27, 16, 2); // (address, cols, rows)

// --- RFID Setup ---
#define RST_PIN 9
#define SS_PIN 53
MFRC522 mfrc522(SS_PIN, RST_PIN);

// Global variables to track display state
unsigned long lastMessageTime = 0;
bool showingMessage = false;

void setup() {
  // 1. Start Serial at 9600 baud
  Serial.begin(9600); 
  
  // 2. Start LCD
  lcd.begin(16, 2); 
  lcd.backlight();
  
  // 3. Start SPI and RFID
  SPI.begin();
  mfrc522.PCD_Init();
  
  displayReadyMessage();
}

void loop() {
  // ----- JOB 1: CHECK FOR A CARD TO SCAN -----
  if (mfrc522.PICC_IsNewCardPresent() && mfrc522.PICC_ReadCardSerial()) {
    
    // A card has been read! Convert its UID to a string.
    String readCardUID = "";
    for (byte i = 0; i < mfrc522.uid.size; i++) {
      readCardUID += (mfrc522.uid.uidByte[i] < 0x10 ? " 0" : " ");
      readCardUID += String(mfrc522.uid.uidByte[i], HEX);
    }
    readCardUID.trim();
    readCardUID.toUpperCase();

    // THIS IS THE KEY: Send the UID to the computer
    Serial.println(readCardUID);

    // Show on the LCD that we sent it
    lcd.clear();
    lcd.print("Sent UID:");
    lcd.setCursor(0, 1);
    lcd.print(readCardUID);

    // Halt the card so it doesn't read 100x a second
    mfrc522.PICC_HaltA();
    mfrc522.PCD_StopCrypto1();
    
    delay(1000); // Wait a sec
  }

  // ----- JOB 2: CHECK FOR A MESSAGE FROM PYTHON -----
  if (Serial.available() > 0) {
    // Read the incoming message (up to a newline)
    String fromPython = Serial.readStringUntil('\n');
    fromPython.trim(); // Remove any whitespace
    
    // Display the message on the LCD with proper formatting
    displayQuote(fromPython);
    
    // Set flag to show we're displaying a message
    showingMessage = true;
    lastMessageTime = millis();
  }

  // Only show ready message if we're not currently showing a message
  // and enough time has passed since the last message
  if (!showingMessage && millis() - lastMessageTime > 5000) {
    displayReadyMessage();
  }
}

// Helper function to display quotes properly on 16x2 LCD
void displayQuote(String quote) {
  lcd.clear();
  
  // Split quote into lines (handle \n)
  int newlinePos = quote.indexOf('\n');
  String line1, line2;
  
  if (newlinePos != -1) {
    // Quote has explicit line break
    line1 = quote.substring(0, newlinePos);
    line2 = quote.substring(newlinePos + 1);
  } else {
    // No line break, try to split intelligently
    if (quote.length() > 16) {
      // Find a good break point (space or punctuation)
      int breakPoint = 16;
      for (int i = 15; i >= 8; i--) {  // Look for break between 8-15 chars
        if (quote.charAt(i) == ' ' || quote.charAt(i) == ',' || 
            quote.charAt(i) == '.' || quote.charAt(i) == '!' || 
            quote.charAt(i) == '?' || quote.charAt(i) == ':') {
          breakPoint = i + 1;
          break;
        }
      }
      line1 = quote.substring(0, breakPoint);
      line2 = quote.substring(breakPoint);
    } else {
      // Short quote, just put on first line
      line1 = quote;
      line2 = "";
    }
  }
  
  // Trim whitespace and ensure lines fit on 16x2 display
  line1.trim();
  line2.trim();
  if (line1.length() > 16) line1 = line1.substring(0, 16);
  if (line2.length() > 16) line2 = line2.substring(0, 16);
  
  // Display on LCD
  lcd.setCursor(0, 0);
  lcd.print(line1);
  lcd.setCursor(0, 1);
  lcd.print(line2);
  
  // Reset the showing message flag after a delay
  showingMessage = false;
}

// Helper function to reset the screen
void displayReadyMessage() {
  lcd.clear();
  lcd.setCursor(0, 0);
  lcd.print("System Ready");
  lcd.setCursor(0, 1);
  lcd.print("Scan card...");
}

