# Greenhouse microclimate monitoring

Team GR2: Danil Ivanilov, Valerii Biloskurskyi.

A smart greenhouse is split into zones. Each zone has an edge node (Raspberry Pi, simulated by a Debian container) with sensors. The edge node keeps raw readings and has its own web page for sensor administration. The central server shows the whole system.

| Part | Folder | Owner |
|---|---|---|
| Central monitoring server | `server/` | Ivanilov |
| Edge node (Raspberry Pi) | `rpi/` | Biloskurskyi |

## Architecture

    rpi (Debian container)                     server (Debian container)
      sensor simulator -> MySQL                  MQTT subscriber -> MongoDB
      Django edge_admin, :9001                   Django monitoring, :9000
      MQTT publisher  ------>  Mosquitto  ------>

Inside each node Supervisor runs uWSGI and Nginx (plus the background commands), Nginx passes requests to uWSGI through a socket.

## Run

    docker compose up --build

- central server: http://localhost:9000
- edge node: http://localhost:9001

First start:

1. Add a zone with code `zone-a` and its sensors on the central server.
2. Add sensors with the same codes on the edge node. The simulator starts writing readings, the publisher sends them to the server.
3. Optional history for analytics: `docker compose exec server python manage.py seed_summaries`.

## Tests

    docker compose exec server python manage.py test monitoring
    docker compose exec rpi python manage.py test edge_admin

## Labs

| Lab | Branch | Description |
|---|---|---|
| 1. Django, uWSGI, Supervisor, Nginx | `lab1` | [docs/lab1.md](docs/lab1.md) |
| 2. Databases: MongoDB and MySQL | `lab2` | [docs/lab2.md](docs/lab2.md) |
| 3. Data analysis | `lab3` | [docs/lab3.md](docs/lab3.md) |
| 4. Unit tests | `lab4` | [docs/lab4.md](docs/lab4.md) |
| 5. Edge and MQTT | `lab5` | [docs/lab5.md](docs/lab5.md) |
