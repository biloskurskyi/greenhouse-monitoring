# Лабораторна робота 1. Django, uWSGI, Supervisor, Nginx

## Мета

Створити Django-проєкти для системи моніторингу теплиці і запустити їх через uWSGI під керуванням Supervisor за сервером Nginx.

## Завдання

| Виконавець | Завдання |
|---|---|
| Іванілов | Загальний веб-інтерфейс системи моніторингу та його розгортання (`server/`) |
| Білоскурський | Веб-інтерфейс на Raspberry Pi для адміністрування датчиків (`rpi/`) |

Raspberry Pi моделюється окремим контейнером з Debian.

## Що зроблено

Центральний сервер, застосунок `monitoring`:

- моделі `Zone` (зона теплиці) і `Sensor` (датчик зони з межами норми) — `server/monitoring/models.py`;
- `ZoneList` — список зон з датчиками, `ZoneCreate`, `SensorCreate` — форми додавання — `server/monitoring/views.py`;
- `SensorForm.clean` відхиляє датчик, у якого нижня межа норми не менша за верхню.

Вузол Raspberry Pi, застосунок `edge_admin`:

- модель `Sensor` з GPIO-піном та інтервалом опитування — `rpi/edge_admin/models.py`;
- `SensorList`, `SensorCreate`, `SensorUpdate`, `SensorToggle` (увімкнути або вимкнути датчик) — `rpi/edge_admin/views.py`;
- пін обмежено діапазоном 2–27, один пін не можна призначити двом датчикам.

Розгортання в обох вузлах однакове, файли лежать у `deploy/`:

- `uwsgi.ini` — uWSGI слухає сокет `127.0.0.1:8080`;
- `supervisor.conf` — Supervisor запускає uWSGI і Nginx та перезапускає їх після збою;
- `nginx.conf` — Nginx приймає HTTP (порт 9000 на сервері, 9001 на RPi) і передає запити в сокет через `uwsgi_pass`.

## Запуск

    docker compose up --build

Сервер: http://localhost:9000, вузол RPi: http://localhost:9001.

## Результати

Стан процесів у контейнері (`docker compose exec server supervisorctl status`):

    nginx                            RUNNING   pid 9, uptime 0:00:13
    uwsgi                            RUNNING   pid 10, uptime 0:00:13

Сторінка зон центрального сервера:

![Зони](img/lab1-server.jpg)

Сторінка датчиків на вузлі RPi:

![Датчики RPi](img/lab1-rpi.jpg)

## Висновки

Отримали два незалежні Django-застосунки: один описує теплицю в цілому, другий керує датчиками конкретного вузла. Обидва працюють не через `runserver`, а через ланцюжок Nginx → сокет → uWSGI → Django. Supervisor тримає процеси запущеними, тому після падіння uWSGI сайт піднімається без ручного втручання.
