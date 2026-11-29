/*
  Prestamos-Esp32: muestra en un OLED SSD1306 (128x64, I2C) el resumen
  que entrega la API (GET /resumen).

  Librerías (Gestor de bibliotecas del Arduino IDE):
    - Adafruit SSD1306
    - Adafruit GFX Library
    - ArduinoJson (v7)

  Placa: "ESP32 Dev Module".
*/
#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include "secrets.h"  // WIFI_SSID, WIFI_PASS, API_URL

const uint8_t PIN_SDA = 21;
const uint8_t PIN_SCL = 22;
const uint8_t OLED_ADDR = 0x3C;  // algunos módulos usan 0x3D
const unsigned long INTERVALO_MS = 30000;
const unsigned long WIFI_TIMEOUT_MS = 15000;

Adafruit_SSD1306 display(128, 64, &Wire, -1);

void mensaje(const char *linea1, const char *linea2 = "") {
  display.clearDisplay();
  display.setTextSize(1);
  display.setCursor(0, 20);
  display.println(linea1);
  display.println(linea2);
  display.display();
}

bool conectarWifi() {
  if (WiFi.status() == WL_CONNECTED) return true;
  mensaje("Conectando WiFi...");
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  unsigned long inicio = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - inicio < WIFI_TIMEOUT_MS) {
    delay(300);
  }
  return WiFi.status() == WL_CONNECTED;
}

void dibujarResumen(JsonDocument &d) {
  display.clearDisplay();
  display.setTextSize(1);

  display.setCursor(0, 0);
  display.printf("Activos:%d  Venc:%d", (int)d["activos"], (int)d["vencidos"]);

  display.setCursor(0, 12);
  display.print("Total prestado");

  display.setTextSize(2);
  display.setCursor(0, 22);
  display.printf("$%ld", (long)d["total"]);

  display.setTextSize(1);
  if (!d["proximo"].isNull()) {
    display.setCursor(0, 44);
    display.printf("Prox: %s", (const char *)d["proximo"]["cliente"]);
    display.setCursor(0, 54);
    display.print((const char *)d["proximo"]["vencimiento"]);
  } else {
    display.setCursor(0, 48);
    display.print("Sin vencimientos");
  }
  display.display();
}

void actualizar() {
  if (!conectarWifi()) {
    mensaje("Sin WiFi", "Reintentando...");
    return;
  }

  HTTPClient http;
  http.setTimeout(8000);
  http.begin(API_URL);
  int codigo = http.GET();

  if (codigo == 200) {
    JsonDocument doc;
    DeserializationError err = deserializeJson(doc, http.getString());
    if (err) {
      mensaje("Respuesta invalida");
    } else {
      dibujarResumen(doc);
    }
  } else {
    char detalle[24];
    snprintf(detalle, sizeof(detalle), "Codigo: %d", codigo);
    mensaje("Error de API", detalle);
  }
  http.end();
}

void setup() {
  Wire.begin(PIN_SDA, PIN_SCL);
  if (!display.begin(SSD1306_SWITCHCAPVCC, OLED_ADDR)) {
    // Sin pantalla no hay nada que hacer: se detiene.
    for (;;) delay(1000);
  }
  display.setTextColor(SSD1306_WHITE);
  actualizar();
}

void loop() {
  delay(INTERVALO_MS);
  actualizar();
}
