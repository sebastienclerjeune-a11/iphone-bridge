// ESP32 BLE HID bridge: keyboard + relative mouse for iOS.
//
// The PC sends newline-delimited JSON over USB serial. This sketch turns each
// message into BLE HID reports that iOS consumes natively (AssistiveTouch).
//
// Libraries (Arduino Library Manager):
//   - ESP32-BLE-Combo  (by Nurrl)  https://github.com/Nurrl/ESP32-BLE-Combo
//   - ArduinoJson      (v6.x)
//
// Board: any ESP32 Dev Module. See README.md for pairing steps.

#include <Arduino.h>
#include <ArduinoJson.h>
#include <BleCombo.h>

BleCombo bleCombo("iPhone Bridge", "iPhoneBridge", 100);

static uint8_t lastButtons = 0;
static uint32_t lastBlink = 0;
static bool ledState = false;

#ifndef LED_PIN
#define LED_PIN 2
#endif

static uint8_t keyFromName(const String &name) {
  if (name == "ENTER")     return KEY_RETURN;
  if (name == "ESC")       return KEY_ESC;
  if (name == "BACKSPACE") return KEY_BACKSPACE;
  if (name == "TAB")       return KEY_TAB;
  if (name == "DELETE")    return KEY_DELETE;
  if (name == "UP")        return KEY_UP_ARROW;
  if (name == "DOWN")      return KEY_DOWN_ARROW;
  if (name == "LEFT")      return KEY_LEFT_ARROW;
  if (name == "RIGHT")     return KEY_RIGHT_ARROW;
  if (name == "HOME")      return KEY_HOME;
  if (name == "END")       return KEY_END;
  if (name == "PAGEUP")    return KEY_PAGE_UP;
  if (name == "PAGEDOWN")  return KEY_PAGE_DOWN;
  return 0;
}

static void applyButtons(uint8_t mask) {
  uint8_t changed = mask ^ lastButtons;

  if (changed & 1) {
    if (mask & 1) bleCombo.press(MOUSE_LEFT); else bleCombo.release(MOUSE_LEFT);
  }
  if (changed & 2) {
    if (mask & 2) bleCombo.press(MOUSE_RIGHT); else bleCombo.release(MOUSE_RIGHT);
  }
  if (changed & 4) {
    if (mask & 4) bleCombo.press(MOUSE_MIDDLE); else bleCombo.release(MOUSE_MIDDLE);
  }
  lastButtons = mask;
}

static void handleLine(const String &line) {
  if (line.isEmpty()) return;

  StaticJsonDocument<512> doc;
  if (deserializeJson(doc, line)) return;

  const char *type = doc["t"] | "";

  if (strcmp(type, "m") == 0) {
    int dx = constrain((int)(doc["dx"] | 0), -127, 127);
    int dy = constrain((int)(doc["dy"] | 0), -127, 127);
    bleCombo.move(dx, dy, 0, 0);
  } else if (strcmp(type, "b") == 0) {
    applyButtons((uint8_t)(doc["b"] | 0));
  } else if (strcmp(type, "c") == 0) {
    bleCombo.click((uint8_t)(doc["b"] | 1));
  } else if (strcmp(type, "s") == 0) {
    int d = constrain((int)(doc["d"] | 0), -127, 127);
    bleCombo.move(0, 0, d, 0);
  } else if (strcmp(type, "k") == 0) {
    const char *text = doc["txt"] | "";
    bleCombo.print(String(text));
  } else if (strcmp(type, "key") == 0) {
    uint8_t key = keyFromName(String((const char *)(doc["k"] | "")));
    if (key) {
      bleCombo.press(key);
      delay(10);
      bleCombo.release(key);
    }
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(LED_PIN, OUTPUT);
  bleCombo.begin();
}

void loop() {
  static String line;
  line.reserve(256);

  while (Serial.available()) {
    char c = (char)Serial.read();
    if (c == '\n') {
      handleLine(line);
      line = "";
    } else if (c != '\r') {
      line += c;
      if (line.length() > 600) line = "";  // junk guard
    }
  }

  // Slow blink while waiting for iOS, solid when connected.
  if (bleCombo.isConnected()) {
    digitalWrite(LED_PIN, HIGH);
  } else if (millis() - lastBlink > 500) {
    lastBlink = millis();
    ledState = !ledState;
    digitalWrite(LED_PIN, ledState ? HIGH : LOW);
  }

  delay(1);
}
