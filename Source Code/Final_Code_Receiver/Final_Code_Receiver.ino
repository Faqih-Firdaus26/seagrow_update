/*****************************************
 * LoRa Receiver - ESP32 Dev Module
 * Receives pH, Salinity & Temperature data via LoRa 433MHz
 * Display on LED Crystal Display
 *****************************************/

#include <SPI.h>
#include <LoRa.h>
#include <Wire.h>
#include <LiquidCrystal_I2C.h>  // For I2C LCD (most common LED Crystal displays)

// ---------- LoRa Pin Configuration ----------
#define LORA_SCK   18   // SCK
#define LORA_MISO  19   // MISO
#define LORA_MOSI  23   // MOSI
#define LORA_SS    5    // CS (NSS)
#define LORA_RST   14   // Reset
#define LORA_DIO0  2    // IRQ

// ---------- Button & LED Pins ----------
#define BUTTON_PIN 15    // Wake up button (with pull-up)
#define STATUS_LED 4     // Status indicator LED

// ---------- Display Configuration ----------
#define LCD_ADDRESS 0x27
#define LCD_COLS 20
#define LCD_ROWS 4

// ---------- System Configuration ----------
#define DISPLAY_SLEEP_TIME 30000  // 30 seconds
#define DEBOUNCE_DELAY 50         // Button debounce
#define LORA_FREQUENCY 433E6      // 433 MHz

// ---------- Objects ----------
LiquidCrystal_I2C lcd(LCD_ADDRESS, LCD_COLS, LCD_ROWS);

// ---------- Global Variables ----------
// Received data structure
struct SensorData {
  int messageID = 0;
  float pH = 0.0;
  float salinity = 0.0;
  float tempC = 0.0;
  float tempF = 0.0;
  float voltagePH = 0.0;
  float voltageSal = 0.0;
  unsigned long timestamp = 0;
  int errorCount = 0;
  int rssi = 0;
  bool isValid = false;
  unsigned long receivedAt = 0;
};

SensorData currentData;
SensorData lastValidData;

// Display control
bool displayActive = true;
unsigned long lastActivityTime = 0;
unsigned long lastUpdateTime = 0;

// Button control
volatile bool buttonPressed = false;
unsigned long lastButtonPress = 0;

// Statistics
unsigned long totalPacketsReceived = 0;
unsigned long totalPacketsFailed = 0;
unsigned long lastPacketTime = 0;

// Display pages
enum DisplayPage {
  PAGE_MAIN,
  PAGE_VOLTAGE,
  PAGE_STATS
};
DisplayPage currentPage = PAGE_MAIN;
int totalPages = 3;

// LoRa status
bool loraInitialized = false;

// ---------- Function Declarations ----------
void IRAM_ATTR handleButtonPress();
bool initializeLoRa();
void initializeLCD();
void parseLoRaMessage(String message);
void updateDisplay();
void displayMainPage();
void displayVoltagePage();
void displayStatsPage();
void sleepDisplay();
void wakeDisplay();
void checkDisplayTimeout();
void blinkStatusLED(int times, int delayMs);
void printReceivedData();

void setup() {
  Serial.begin(115200);
  while (!Serial && millis() < 5000);
  
  Serial.println("=== LoRa Receiver - pH, Salinity & Temperature ===");
  Serial.println("=== ESP32 with LED Crystal Display ===");
  
  // ---------- Pin Configuration ----------
  pinMode(BUTTON_PIN, INPUT_PULLUP);
  pinMode(STATUS_LED, OUTPUT);
  digitalWrite(STATUS_LED, LOW);
  
  // Attach interrupt for button
  attachInterrupt(digitalPinToInterrupt(BUTTON_PIN), handleButtonPress, FALLING);
  
  // ---------- Initialize LCD ----------
  Serial.println("Initializing LCD...");
  initializeLCD();
  
  // ---------- Initialize LoRa ----------
  Serial.println("Initializing LoRa Receiver...");
  loraInitialized = initializeLoRa();
  
  if (loraInitialized) {
    lcd.setCursor(0, 3);
    lcd.print("LoRa: OK  Waiting...");
    Serial.println("✓ System ready - Listening for data...");
  } else {
    lcd.setCursor(0, 3);
    lcd.print("LoRa: FAILED!");
    Serial.println("✗ LoRa initialization failed!");
  }
  
  blinkStatusLED(3, 200);
  lastActivityTime = millis();
  
  Serial.println("==========================================");
}

void loop() {
  // Check for incoming LoRa packets (continues even when display is asleep)
  int packetSize = LoRa.parsePacket();
  if (packetSize) {
    String received = "";
    
    // Read packet
    while (LoRa.available()) {
      received += (char)LoRa.read();
    }
    
    // Get RSSI
    currentData.rssi = LoRa.packetRssi();
    currentData.receivedAt = millis();
    
    Serial.println("\n>>> Packet Received <<<");
    Serial.println("Raw: " + received);
    Serial.println("RSSI: " + String(currentData.rssi) + " dBm");
    
    // Parse message
    parseLoRaMessage(received);
    
    if (currentData.isValid) {
      totalPacketsReceived++;
      lastValidData = currentData;
      lastPacketTime = millis();
      
      printReceivedData();
      
      // Wake display and reset timer
      if (!displayActive) {
        wakeDisplay();
      }
      lastActivityTime = millis();
      
      // Update display
      updateDisplay();
      
      // Blink LED to indicate reception
      digitalWrite(STATUS_LED, HIGH);
      delay(50);
      digitalWrite(STATUS_LED, LOW);
    } else {
      totalPacketsFailed++;
      Serial.println("✗ Invalid packet data");
    }
  }
  
  // Check button press
  if (buttonPressed) {
    unsigned long currentTime = millis();
    if (currentTime - lastButtonPress > DEBOUNCE_DELAY) {
      lastButtonPress = currentTime;
      
      if (!displayActive) {
        // Wake up display
        wakeDisplay();
        Serial.println("Display awakened by button");
      } else {
        // Cycle through pages
        currentPage = (DisplayPage)((currentPage + 1) % totalPages);
        updateDisplay();
        Serial.println("Page changed to: " + String(currentPage));
      }
      
      lastActivityTime = millis();
      blinkStatusLED(1, 100);
    }
    buttonPressed = false;
  }
  
  // Check display timeout
  checkDisplayTimeout();
  
  delay(10);
}

// ---------- Interrupt Handler ----------
void IRAM_ATTR handleButtonPress() {
  buttonPressed = true;
}

// ---------- LoRa Initialization ----------
bool initializeLoRa() {
  LoRa.setPins(LORA_SS, LORA_RST, LORA_DIO0);
  
  Serial.println("Starting LoRa receiver...");
  Serial.println("  Frequency: " + String(LORA_FREQUENCY/1E6) + " MHz");
  
  if (!LoRa.begin(LORA_FREQUENCY)) {
    Serial.println("✗ LoRa initialization failed!");
    return false;
  }
  
  // Configure LoRa parameters (must match transmitter)
  LoRa.setSpreadingFactor(12);
  LoRa.setSignalBandwidth(125E3);
  LoRa.setCodingRate4(5);
  LoRa.setPreambleLength(8);
  LoRa.setSyncWord(0x12);
  LoRa.enableCrc();
  
  Serial.println("✓ LoRa initialized successfully");
  Serial.println("  Spreading Factor: 12");
  Serial.println("  Bandwidth: 125 kHz");
  Serial.println("  Coding Rate: 4/5");
  Serial.println("  Sync Word: 0x12");
  
  return true;
}

// ---------- LCD Initialization ----------
void initializeLCD() {
  Wire.begin();
  lcd.init();
  lcd.backlight();
  lcd.clear();
  
  // Startup screen
  lcd.setCursor(0, 0);
  lcd.print("  LoRa Receiver");
  lcd.setCursor(0, 1);
  lcd.print("  pH, Sal & Temp");
  lcd.setCursor(0, 2);
  lcd.print("  Monitor System");
  
  delay(2000);
  lcd.clear();
  
  Serial.println("✓ LCD initialized");
}

// ---------- Parse LoRa Message ----------
void parseLoRaMessage(String message) {
  // Reset validity flag
  currentData.isValid = false;
  
  // Message format: ID:123|pH:7.50|Sal:35000|TempC:25.50|TempF:77.90|V1:2.345|V2:1.234|T:12345|E:0
  
  int idPos = message.indexOf("ID:");
  int pHPos = message.indexOf("|pH:");
  int salPos = message.indexOf("|Sal:");
  int tempCPos = message.indexOf("|TempC:");
  int tempFPos = message.indexOf("|TempF:");
  int v1Pos = message.indexOf("|V1:");
  int v2Pos = message.indexOf("|V2:");
  int tPos = message.indexOf("|T:");
  int ePos = message.indexOf("|E:");
  
  if (idPos == -1 || pHPos == -1 || salPos == -1) {
    Serial.println("Parse error: Missing required fields");
    return;
  }
  
  try {
    // Extract message ID
    String idStr = message.substring(idPos + 3, pHPos);
    currentData.messageID = idStr.toInt();
    
    // Extract pH
    String pHStr = message.substring(pHPos + 4, salPos);
    if (pHStr != "ERR") {
      currentData.pH = pHStr.toFloat();
    } else {
      currentData.pH = -999;
    }
    
    // Extract Salinity
    String salStr = message.substring(salPos + 5, tempCPos);
    if (salStr != "ERR") {
      currentData.salinity = salStr.toFloat();
    } else {
      currentData.salinity = -999;
    }
    
    // Extract Temperature C
    if (tempCPos != -1 && tempFPos != -1) {
      String tempCStr = message.substring(tempCPos + 7, tempFPos);
      if (tempCStr != "ERR") {
        currentData.tempC = tempCStr.toFloat();
      } else {
        currentData.tempC = -999;
      }
    }
    
    // Extract Temperature F
    if (tempFPos != -1 && v1Pos != -1) {
      String tempFStr = message.substring(tempFPos + 7, v1Pos);
      if (tempFStr != "ERR") {
        currentData.tempF = tempFStr.toFloat();
      } else {
        currentData.tempF = -999;
      }
    }
    
    // Extract Voltage 1 (pH)
    if (v1Pos != -1 && v2Pos != -1) {
      String v1Str = message.substring(v1Pos + 4, v2Pos);
      if (v1Str != "ERR") {
        currentData.voltagePH = v1Str.toFloat();
      } else {
        currentData.voltagePH = -999;
      }
    }
    
    // Extract Voltage 2 (Salinity)
    if (v2Pos != -1 && tPos != -1) {
      String v2Str = message.substring(v2Pos + 4, tPos);
      if (v2Str != "ERR") {
        currentData.voltageSal = v2Str.toFloat();
      } else {
        currentData.voltageSal = -999;
      }
    }
    
    // Extract Timestamp
    if (tPos != -1 && ePos != -1) {
      String tStr = message.substring(tPos + 3, ePos);
      currentData.timestamp = tStr.toInt();
    }
    
    // Extract Error Count
    if (ePos != -1) {
      String eStr = message.substring(ePos + 3);
      currentData.errorCount = eStr.toInt();
    }
    
    currentData.isValid = true;
    
  } catch (...) {
    Serial.println("Parse error: Exception occurred");
    currentData.isValid = false;
  }
}

// ---------- Display Functions ----------
void updateDisplay() {
  if (!displayActive) return;
  
  lcd.clear();
  
  switch (currentPage) {
    case PAGE_MAIN:
      displayMainPage();
      break;
    case PAGE_VOLTAGE:
      displayVoltagePage();
      break;
    case PAGE_STATS:
      displayStatsPage();
      break;
  }
  
  lastUpdateTime = millis();
}

void displayMainPage() {
  // Line 0: Header
  lcd.setCursor(0, 0);
  lcd.print("MSG#");
  lcd.print(lastValidData.messageID);
  lcd.setCursor(10, 0);
  lcd.print("RSSI:");
  lcd.print(lastValidData.rssi);
  lcd.print("dBm");
  
  // Line 1: pH
  lcd.setCursor(0, 1);
  lcd.print("pH: ");
  if (lastValidData.pH != -999) {
    lcd.print(lastValidData.pH, 2);
  } else {
    lcd.print("ERROR");
  }
  
  // Line 2: Salinity
  lcd.setCursor(0, 2);
  lcd.print("Sal: ");
  if (lastValidData.salinity != -999) {
    lcd.print((int)lastValidData.salinity);
    lcd.print(" ppm");
  } else {
    lcd.print("ERROR");
  }
  
  // Line 3: Temperature
  lcd.setCursor(0, 3);
  lcd.print("Temp: ");
  if (lastValidData.tempC != -999) {
    lcd.print(lastValidData.tempC, 1);
    lcd.print("C ");
    lcd.print(lastValidData.tempF, 1);
    lcd.print("F");
  } else {
    lcd.print("ERROR");
  }
}

void displayVoltagePage() {
  // Line 0: Header
  lcd.setCursor(0, 0);
  lcd.print("VOLTAGE READINGS");
  
  // Line 1: pH Voltage
  lcd.setCursor(0, 1);
  lcd.print("pH Volt: ");
  if (lastValidData.voltagePH != -999) {
    lcd.print(lastValidData.voltagePH, 3);
    lcd.print(" V");
  } else {
    lcd.print("ERROR");
  }
  
  // Line 2: Salinity Voltage
  lcd.setCursor(0, 2);
  lcd.print("Sal Volt: ");
  if (lastValidData.voltageSal != -999) {
    lcd.print(lastValidData.voltageSal, 3);
    lcd.print(" V");
  } else {
    lcd.print("ERROR");
  }
  
  // Line 3: Uptime
  lcd.setCursor(0, 3);
  lcd.print("Uptime: ");
  lcd.print(lastValidData.timestamp);
  lcd.print("s");
}

void displayStatsPage() {
  // Line 0: Header
  lcd.setCursor(0, 0);
  lcd.print("STATISTICS");
  
  // Line 1: Total packets
  lcd.setCursor(0, 1);
  lcd.print("RX: ");
  lcd.print(totalPacketsReceived);
  lcd.print(" OK: ");
  lcd.print(totalPacketsReceived);
  
  // Line 2: Failed packets
  lcd.setCursor(0, 2);
  lcd.print("Failed: ");
  lcd.print(totalPacketsFailed);
  
  // Line 3: Last packet time
  lcd.setCursor(0, 3);
  if (lastPacketTime > 0) {
    unsigned long secondsAgo = (millis() - lastPacketTime) / 1000;
    lcd.print("Last: ");
    lcd.print(secondsAgo);
    lcd.print("s ago");
  } else {
    lcd.print("No data yet");
  }
}

void sleepDisplay() {
  if (!displayActive) return;
  
  displayActive = false;
  lcd.noBacklight();
  lcd.clear();
  
  Serial.println("Display entering sleep mode");
  Serial.println("(Background reception continues)");
}

void wakeDisplay() {
  if (displayActive) return;
  
  displayActive = true;
  lcd.backlight();
  updateDisplay();
  
  Serial.println("Display awakened");
}

void checkDisplayTimeout() {
  if (displayActive && (millis() - lastActivityTime >= DISPLAY_SLEEP_TIME)) {
    sleepDisplay();
  }
}

// ---------- Utility Functions ----------
void blinkStatusLED(int times, int delayMs) {
  for (int i = 0; i < times; i++) {
    digitalWrite(STATUS_LED, HIGH);
    delay(delayMs);
    digitalWrite(STATUS_LED, LOW);
    delay(delayMs);
  }
}

void printReceivedData() {
  Serial.println("=== Parsed Data ===");
  Serial.println("Message ID: " + String(currentData.messageID));
  Serial.println("pH: " + (currentData.pH != -999 ? String(currentData.pH, 2) : "ERROR"));
  Serial.println("Salinity: " + (currentData.salinity != -999 ? String(currentData.salinity, 0) + " ppm" : "ERROR"));
  Serial.println("Temp C: " + (currentData.tempC != -999 ? String(currentData.tempC, 2) + " °C" : "ERROR"));
  Serial.println("Temp F: " + (currentData.tempF != -999 ? String(currentData.tempF, 2) + " °F" : "ERROR"));
  Serial.println("Voltage pH: " + (currentData.voltagePH != -999 ? String(currentData.voltagePH, 3) + " V" : "ERROR"));
  Serial.println("Voltage Sal: " + (currentData.voltageSal != -999 ? String(currentData.voltageSal, 3) + " V" : "ERROR"));
  Serial.println("Timestamp: " + String(currentData.timestamp) + "s");
  Serial.println("Error Count: " + String(currentData.errorCount));
  Serial.println("RSSI: " + String(currentData.rssi) + " dBm");
  Serial.println("==================");
}