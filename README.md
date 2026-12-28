# Warung Selera Jalanan (52224224331)

DevOps Essentials Practical Test: Docker and Docker Hub.

A street food ordering website with a fridge monitor and delivery tracking. Four containers run from one Compose file and talk over MQTT.

## Links

- Google Site: https://sites.google.com/view/warung-52224224331
- Docker Hub: https://hub.docker.com/r/arifhaikal7667/stall-web
- Docker Hub: https://hub.docker.com/r/arifhaikal7667/stall-fridge-sim
- Docker Hub: https://hub.docker.com/r/arifhaikal7667/stall-delivery-sim

The Order Online, Fridge Monitor and Delivery Tracking pages of the Google Site show the live app, so they only load while the host computer is on.

## Files

| Path | Purpose |
|---|---|
| `Dockerfile`, `nginx.conf`, `index.html` | Tasks 1 to 3: ordering page served by nginx (`stall-web` 1.x) |
| `web/` | Tasks 4 and 5: Flask app that stores orders (`stall-web` 2.x) |
| `fridge-sim/` | Fridge temperature simulator |
| `delivery-sim/` | Delivery status simulator |
| `mosquitto/mosquitto.conf` | MQTT broker configuration |
| `wokwi/` | ESP32 freezer circuit and sketch for Wokwi |
| `docker-compose.yml` | Task 4: starts all four services |

## Run

The published images are built for `linux/arm64` (Apple Silicon). On other computers, build them from the folders above first.

1. Copy the example settings, then set `DOCKERHUB_USER` to `arifhaikal7667` and choose your own `MQTT_PASS` in `.env`:

   ```bash
   cp .env.example .env
   ```

2. Create the broker login with the same password:

   ```bash
   set -a; source .env; set +a
   docker run --rm -e MQTT_USER -e MQTT_PASS -v "$PWD/mosquitto:/mosquitto/config" eclipse-mosquitto:2 sh -c 'mosquitto_passwd -b -c /mosquitto/config/passwd "$MQTT_USER" "$MQTT_PASS"'
   ```

3. Start the services and open http://localhost:8080:

   ```bash
   docker compose up -d
   ```

## AI assistance

The starter did not include the Flask app, simulators or Wokwi sketch, so they were written with AI assistance, as was this README. I built, tested, pushed and ran the Docker images, and collected the evidence myself.
