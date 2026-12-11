// ESP32 BLE HID bridge: keyboard + relative mouse for iOS.
//
// The PC sends newline-delimited JSON over USB serial. This sketch turns each
// message into BLE HID reports that iOS consumes natively (AssistiveTouch).
//
// Libraries (Arduino Library Manager):
//   - ESP32-BLE-Combo  by blackketter
//       https://github.com/blackketter/ESP32-BLE-Combo
//     (provides the `Keyboard` and `Mouse` objects this sketch uses)
//   - ArduinoJson      (v6.x or v7.x; this sketch supports both)
//
// Board: any ESP32 Dev Module. See README.md for pairing steps.

#include <Arduino.h>
#include <ArduinoJson.h>
#include <BleCombo.h>

// Custom instances so the iPhone shows a nice name in the Bluetooth list.
// (`Keyboard`/`Mouse` from the library would show up as "ESP32 Keyboard/Mouse".)
static BleComboKeyboard hidKeyboard("iPhone Bridge", "Espressif", 100);
static BleComboMouse hidMouse(&hidKeyboard);

#define LED_PIN 2

static uint8_t lastButtons = 0;
static uint32_t lastBlink = 0;
static bool ledState = false;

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

  if (changed & MOUSE_LEFT) {
    if (mask & MOUSE_LEFT) hidMouse.press(MOUSE_LEFT); else hidMouse.release(MOUSE_LEFT);
  }
  if (changed & MOUSE_RIGHT) {
    if (mask & MOUSE_RIGHT) hidMouse.press(MOUSE_RIGHT); else hidMouse.release(MOUSE_RIGHT);
  }
  if (changed & MOUSE_MIDDLE) {
    if (mask & MOUSE_MIDDLE) hidMouse.press(MOUSE_MIDDLE); else hidMouse.release(MOUSE_MIDDLE);
  }
  lastButtons = mask;
}

static void handleLine(const String &line) {
  if (line.isEmpty()) return;

  // Works with both ArduinoJson 6 (StaticJsonDocument) and 7 (JsonDocument).
#if ARDUINOJSON_VERSION_MAJOR >= 7
  JsonDocument doc;
#else
  StaticJsonDocument<768> doc;
#endif
  if (deserializeJson(doc, line)) return;

  const char *type = doc["t"] | "";

  if (strcmp(type, "m") == 0) {
    int dx = constrain((int)(doc["dx"] | 0), -127, 127);
    int dy = constrain((int)(doc["dy"] | 0), -127, 127);
    hidMouse.move((signed char)dx, (signed char)dy, 0, 0);
  } else if (strcmp(type, "b") == 0) {
    applyButtons((uint8_t)(doc["b"] | 0));
  } else if (strcmp(type, "c") == 0) {
    hidMouse.click((uint8_t)(doc["b"] | 1));
  } else if (strcmp(type, "s") == 0) {
    int d = constrain((int)(doc["d"] | 0), -127, 127);
    hidMouse.move(0, 0, (signed char)d, 0);
  } else if (strcmp(type, "k") == 0) {
    const char *text = doc["txt"] | "";
    hidKeyboard.print(String(text));
  } else if (strcmp(type, "key") == 0) {
    uint8_t key = keyFromName(String((const char *)(doc["k"] | "")));
    if (key) {
      hidKeyboard.press(key);
      delay(10);
      hidKeyboard.release(key);
    }
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(LED_PIN, OUTPUT);
  hidKeyboard.begin();
  hidMouse.begin();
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
  if (hidKeyboard.isConnected()) {
    digitalWrite(LED_PIN, HIGH);
  } else if (millis() - lastBlink > 500) {
    lastBlink = millis();
    ledState = !ledState;
    digitalWrite(LED_PIN, ledState ? HIGH : LOW);
  }

  delay(1);
}
