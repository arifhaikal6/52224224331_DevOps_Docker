// Freezer monitor for Warung Selera Jalanan (52224224331)
// ESP32 + DHT22 -> MQTT -> website
#include <WiFi.h>
#include <PubSubClient.h>
#include <DHT.h>

const char* WIFI_SSID = "Wokwi-GUEST";
const char* WIFI_PASS = "";
const char* MQTT_HOST = "broker.hivemq.com";
const int MQTT_PORT = 1883;
const char* MQTT_TOPIC = "warung-52224224331/freezer/temp";

const int DHT_PIN = 15;
const int LED_PIN = 2;
const float ALERT_ABOVE_C = -15.0;
const unsigned long INTERVAL_MS = 5000;

DHT dht(DHT_PIN, DHT22);
WiFiClient wifi;
PubSubClient mqtt(wifi);
unsigned long lastSend = 0;

void connectMqtt() {
  while (!mqtt.connected()) {
    String clientId = "warung-esp32-" + String((uint32_t)esp_random(), HEX);
    Serial.print("Connecting to MQTT... ");
    if (mqtt.connect(clientId.c_str())) {
      Serial.println("connected");
    } else {
      Serial.printf("failed, rc=%d\n", mqtt.state());
      delay(2000);
    }
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(LED_PIN, OUTPUT);
  dht.begin();

  Serial.print("Connecting to WiFi");
  WiFi.begin(WIFI_SSID, WIFI_PASS, 6);
  while (WiFi.status() != WL_CONNECTED) {
    delay(250);
    Serial.print(".");
  }
  Serial.println(" connected");
  mqtt.setServer(MQTT_HOST, MQTT_PORT);
}

void loop() {
  if (!mqtt.connected()) connectMqtt();
  mqtt.loop();

  if (lastSend != 0 && millis() - lastSend < INTERVAL_MS) return;
  lastSend = millis();

  float temp = dht.readTemperature();
  float humidity = dht.readHumidity();
  if (isnan(temp) || isnan(humidity)) {
    Serial.println("Sensor read failed");
    return;
  }

  digitalWrite(LED_PIN, temp > ALERT_ABOVE_C ? HIGH : LOW);

  char payload[64];
  snprintf(payload, sizeof(payload), "{\"temp\": %.1f, \"humidity\": %.0f}", temp, humidity);
  mqtt.publish(MQTT_TOPIC, payload);
  Serial.printf("%s %s%s\n", MQTT_TOPIC, payload, temp > ALERT_ABOVE_C ? "  ALERT" : "");
}
