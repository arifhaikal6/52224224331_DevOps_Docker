"""Delivery simulator: moves each new order from placed to delivered over MQTT."""
import json
import os
import signal
import sys
import threading
import time

import paho.mqtt.client as mqtt

HOST = os.getenv("MQTT_HOST", "localhost")
PORT = int(os.getenv("MQTT_PORT", "1883"))
USER = os.getenv("MQTT_USER")
PASSWORD = os.getenv("MQTT_PASS")
TLS = os.getenv("MQTT_TLS", "false").lower() == "true"
PREFIX = os.getenv("TOPIC_PREFIX", "stall")
STEP_S = float(os.getenv("STATUS_INTERVAL_S", "15"))
STATUSES = ["placed", "preparing", "out_for_delivery", "delivered"]


def deliver(client, order_id):
    for i, status in enumerate(STATUSES):
        if i:
            time.sleep(STEP_S)
        client.publish(f"{PREFIX}/orders/{order_id}/status", status, qos=1, retain=True)
        print(f"order {order_id}: {status}", flush=True)


def on_connect(client, userdata, flags, reason_code, properties):
    print(f"Broker {HOST}:{PORT} connection: {reason_code}", flush=True)
    if not reason_code.is_failure:
        client.subscribe(f"{PREFIX}/orders/new", qos=1)


def on_message(client, userdata, msg):
    try:
        order_id = str(json.loads(msg.payload)["orderId"])
    except (ValueError, KeyError, TypeError):
        print(f"Ignored invalid order: {msg.payload!r}", flush=True)
        return
    threading.Thread(target=deliver, args=(client, order_id), daemon=True).start()


def main():
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.on_connect = on_connect
    client.on_message = on_message
    if USER:
        client.username_pw_set(USER, PASSWORD)
    if TLS:
        client.tls_set()
    client.reconnect_delay_set(1, 10)
    client.connect_async(HOST, PORT)
    client.loop_forever(retry_first_connection=True)


if __name__ == "__main__":
    main()
