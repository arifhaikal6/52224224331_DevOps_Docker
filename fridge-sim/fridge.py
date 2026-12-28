"""Fridge simulator: publishes temperature readings and alerts over MQTT."""
import json
import os
import random
import signal
import sys
import time
from datetime import datetime, timezone

import paho.mqtt.client as mqtt

HOST = os.getenv("MQTT_HOST", "localhost")
PORT = int(os.getenv("MQTT_PORT", "1883"))
USER = os.getenv("MQTT_USER")
PASSWORD = os.getenv("MQTT_PASS")
TLS = os.getenv("MQTT_TLS", "false").lower() == "true"
PREFIX = os.getenv("TOPIC_PREFIX", "stall")
FRIDGE_ID = os.getenv("FRIDGE_ID", "fridge-01")
INTERVAL = float(os.getenv("PUBLISH_INTERVAL_S", "5"))
BASE_TEMP = float(os.getenv("BASE_TEMP_C", "3.5"))
THRESHOLD = float(os.getenv("ALERT_THRESHOLD_C", "5.0"))


def on_connect(client, userdata, flags, reason_code, properties):
    print(f"Broker {HOST}:{PORT} connection: {reason_code}", flush=True)


def main():
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.on_connect = on_connect
    if USER:
        client.username_pw_set(USER, PASSWORD)
    if TLS:
        client.tls_set()
    client.reconnect_delay_set(1, 10)
    client.connect_async(HOST, PORT)
    client.loop_start()  # keeps retrying until the broker is ready

    base = f"{PREFIX}/fridge/{FRIDGE_ID}"
    high_count = 0
    while True:
        if not client.is_connected():
            print(f"Waiting for broker {HOST}:{PORT}", flush=True)
            time.sleep(2)
            continue

        door_open = random.random() < 0.1
        temp = round(BASE_TEMP + random.uniform(-0.5, 0.5) + (0.5 if door_open else 0), 1)
        ts = datetime.now(timezone.utc).isoformat(timespec="seconds")
        reading = {"fridgeId": FRIDGE_ID, "tempC": temp, "doorOpen": door_open, "ts": ts}
        client.publish(f"{base}/telemetry", json.dumps(reading))
        print(f"telemetry {reading}", flush=True)

        # Alert after every 3 readings in a row above the threshold
        high_count = high_count + 1 if temp > THRESHOLD else 0
        if high_count == 3:
            alert = {
                "fridgeId": FRIDGE_ID,
                "tempC": temp,
                "message": f"Temperature above {THRESHOLD} C for 3 readings",
                "ts": ts,
            }
            client.publish(f"{base}/alert", json.dumps(alert))
            print(f"ALERT {alert}", flush=True)
            high_count = 0
        time.sleep(INTERVAL)


if __name__ == "__main__":
    main()
