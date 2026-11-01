# Greenhouse microclimate monitoring

Team GR2: Danil Ivanilov, Valerii Biloskurskyi.

A smart greenhouse is split into zones. Each zone has an edge node (Raspberry Pi, simulated by a Debian container) with sensors. The edge node keeps raw readings and has its own web page for sensor administration. The central server shows the whole system.

| Part | Folder | Owner |
|---|---|---|
| Central monitoring server | `server/` | Ivanilov |
| Edge node (Raspberry Pi) | `rpi/` | Biloskurskyi |

## Run

    docker compose up --build

- central server: http://localhost:9000
- edge node: http://localhost:9001

## Labs

Each lab lives in its own branch (`lab1` ... `lab5`) and is described in `docs/labN.md`.
