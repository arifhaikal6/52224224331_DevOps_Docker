"""Ordering web app: stores orders in SQLite and shows fridge and delivery data from MQTT."""
import gzip
import json
import os
import sqlite3
import time
from contextlib import closing
from datetime import datetime, timezone

import paho.mqtt.client as mqtt
from flask import Flask, jsonify, render_template, request

STALL_NAME = os.getenv("STALL_NAME", "Warung Selera Jalanan")
DB_PATH = os.getenv("DB_PATH", "/data/orders.db")
HOST = os.getenv("MQTT_HOST", "localhost")
PORT = int(os.getenv("MQTT_PORT", "1883"))
USER = os.getenv("MQTT_USER")
PASSWORD = os.getenv("MQTT_PASS")
TLS = os.getenv("MQTT_TLS", "false").lower() == "true"
PREFIX = os.getenv("TOPIC_PREFIX", "stall")
STATUSES = ("placed", "preparing", "out_for_delivery", "delivered")

app = Flask(__name__)
fridges = {}  # latest reading and alert for each fridge


def db():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with closing(db()) as conn, conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS orders (id INTEGER PRIMARY KEY AUTOINCREMENT,"
            " items TEXT NOT NULL, address TEXT NOT NULL, total REAL NOT NULL,"
            " status TEXT NOT NULL, created TEXT NOT NULL)"
        )


# ---------- MQTT ----------
def on_connect(client, userdata, flags, reason_code, properties):
    print(f"Broker {HOST}:{PORT} connection: {reason_code}", flush=True)
    if not reason_code.is_failure:
        client.subscribe([(f"{PREFIX}/fridge/#", 0), (f"{PREFIX}/orders/+/status", 1)])


def on_message(client, userdata, msg):
    parts = msg.topic[len(PREFIX) + 1:].split("/")
    try:
        if parts[0] == "fridge" and parts[2] in ("telemetry", "alert"):
            entry = fridges.setdefault(parts[1], {})
            entry[parts[2]] = json.loads(msg.payload)
            if parts[2] == "telemetry":
                entry["received"] = time.time()
        elif parts[0] == "orders" and parts[2] == "status":
            status = msg.payload.decode()
            if status in STATUSES:
                with closing(db()) as conn, conn:
                    conn.execute("UPDATE orders SET status = ? WHERE id = ?", (status, int(parts[1])))
                print(f"order {parts[1]}: {status}", flush=True)
    except (ValueError, IndexError) as exc:
        print(f"Ignored message on {msg.topic}: {exc}", flush=True)


def start_mqtt():
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.on_connect = on_connect
    client.on_message = on_message
    if USER:
        client.username_pw_set(USER, PASSWORD)
    if TLS:
        client.tls_set()
    client.reconnect_delay_set(1, 10)
    client.connect_async(HOST, PORT)
    client.loop_start()  # keeps retrying until the broker is ready
    return client


init_db()
mqtt_client = start_mqtt()


@app.after_request
def compress(response):
    """Compress pages so they load quickly through a slow tunnel."""
    if (
        response.status_code == 200
        and response.mimetype in ("text/html", "text/css", "application/json")
        and "gzip" in request.headers.get("Accept-Encoding", "")
    ):
        response.direct_passthrough = False
        data = response.get_data()
        if len(data) > 500:
            response.set_data(gzip.compress(data))
            response.headers["Content-Encoding"] = "gzip"
            response.headers.add("Vary", "Accept-Encoding")
    return response


# ---------- Pages ----------
@app.get("/")
def home():
    return render_template("index.html", stall_name=STALL_NAME)


@app.get("/fridge")
def fridge_page():
    return render_template("fridge.html", stall_name=STALL_NAME, page="fridge")


@app.get("/delivery")
def delivery_page():
    return render_template("delivery.html", stall_name=STALL_NAME, page="delivery")


@app.get("/health")
def health():
    with closing(db()) as conn:
        conn.execute("SELECT 1 FROM orders LIMIT 1")
    return jsonify(status="ok", mqtt=mqtt_client.is_connected())


# ---------- API ----------
@app.post("/api/orders")
def create_order():
    data = request.get_json(silent=True)
    try:
        address = str(data["address"]).strip()[:200]
        items = [
            {"name": str(i["name"])[:80], "qty": int(i["qty"]), "price": round(float(i["price"]), 2)}
            for i in data["items"]
        ]
    except (TypeError, KeyError, ValueError):
        return jsonify(error="Invalid order"), 400
    if not address:
        return jsonify(error="Please enter your name and address"), 400
    if not 1 <= len(items) <= 50 or any(not 1 <= i["qty"] <= 99 or not 0 <= i["price"] <= 999 for i in items):
        return jsonify(error="Invalid items"), 400

    total = round(sum(i["qty"] * i["price"] for i in items), 2)
    created = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with closing(db()) as conn, conn:
        order_id = conn.execute(
            "INSERT INTO orders (items, address, total, status, created) VALUES (?, ?, ?, 'placed', ?)",
            (json.dumps(items), address, total, created),
        ).lastrowid
    order = {"orderId": str(order_id), "items": items, "address": address}
    mqtt_client.publish(f"{PREFIX}/orders/new", json.dumps(order), qos=1)
    print(f"order {order_id}: new, RM {total:.2f}", flush=True)
    return jsonify(orderId=order_id), 201


@app.get("/api/orders")
def list_orders():
    # The address is left out because this page is public
    with closing(db()) as conn:
        rows = conn.execute("SELECT id, items, total, status, created FROM orders ORDER BY id DESC LIMIT 20").fetchall()
    return jsonify([{**dict(r), "items": json.loads(r["items"])} for r in rows])


@app.get("/api/fridge")
def fridge_data():
    now = time.time()
    return jsonify([
        {"id": fid, "reading": f.get("telemetry"), "alert": f.get("alert"),
         "ageS": round(now - f["received"]) if "received" in f else None}
        for fid, f in sorted(list(fridges.items()))
    ])
